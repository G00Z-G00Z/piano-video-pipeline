"""Render a piece into a video and its thumbnail, or one frame of it."""

import tempfile
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass, replace
from pathlib import Path

from piano_video.application.ports import Tools
from piano_video.application.thumbnail import draw_thumbnail
from piano_video.domain.alignment import AudioAlignment, estimate_alignment
from piano_video.domain.errors import ConfigError
from piano_video.domain.hands import (
    assign_channels,
    override_hands,
    release_before_restrike,
    single_hand,
    smart_hands,
)
from piano_video.domain.notes import Note, Pedal
from piano_video.domain.overlay import build_overlay
from piano_video.domain.settings import Piece
from piano_video.domain.timeline import fall_seconds, plan_timeline

# frames rendered before a previewed one, so effects look as they will in the video
PREVIEW_WARMUP_SECONDS = 3.0


@dataclass(frozen=True)
class RenderResult:
    path: Path  # the MP4, the PNG of a preview or the JPG of a thumbnail
    duration: float | None  # seconds of the whole video, also for a preview
    title: str
    composer: str
    pianist: str
    warnings: tuple[str, ...]
    thumbnail: Path | None = None


class RenderPiece:
    def __init__(self, tools: Tools, log: Callable[[str], None] = print, warnings: list[str] | None = None):
        """`warnings` collects them, so they are still there when the render fails."""
        self.tools, self.log = tools, log
        self.warnings = [] if warnings is None else warnings

    def _warn(self, message: str) -> None:
        self.warnings.append(message)
        self.log(f"AVISO: {message}")

    def __call__(self, piece: Piece, output_dir: Path, at: float | None = None) -> RenderResult:
        """Write the video and its thumbnail, or with `at` only the PNG of the frame at that second."""
        video, style = piece.video, piece.style
        notes, pedals = self._read(piece)
        if at is None:
            self.tools.compositor.check(piece.render)  # before minutes of work

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            wav = work / "audio.wav"
            alignment = self._audio(piece, notes, wav)
            notes = self._hands(piece, notes, alignment.scale)
            # the thumbnail stays on the MIDI clock, so it does not depend on the recording
            played, pressed = notes, pedals
            # the renderer and the text run on the recording's speed
            scale = alignment.scale
            notes = [replace(n, onset=n.onset * scale, duration=n.duration * scale) for n in notes]
            pedals = [Pedal(p.time * scale, p.value) for p in pedals]
            notes = release_before_restrike(notes)

            keys = (style.visualizer["min-key"], style.visualizer["max-key"])
            hidden = sum(1 for n in notes if not keys[0] <= n.pitch <= keys[1])
            if hidden:
                self._warn(f"{hidden} notas quedan fuera del teclado (min-key, max-key)")
            keyboard = style.visualizer["keyboard-size"]
            timeline = plan_timeline(
                min(n.onset for n in notes),
                max(n.onset + n.duration for n in notes),
                alignment.offset,
                self.tools.audio.seconds(wav),
                piece.cards,
                fall_seconds(keyboard, style.visualizer["time-scale"]),
                video.fps,
            )
            if at is not None and not 0 <= at < timeline.duration:
                raise ConfigError(f"--at debe estar entre 0 y {timeline.duration:.1f} s")
            overlay = build_overlay(
                notes, video, style.text, style.card, piece.title, piece.composer, piece.pianist,
                piece.cards, timeline.first_note, timeline.duration, keyboard, keys,
            )
            if piece.pianist and overlay.credit is None:
                self._warn("no hay espacio fuera de las teclas para el crédito permanente")
            subtitles = work / "text.ass"
            self.tools.text.write(overlay, video, style, subtitles)

            first, count = 0, timeline.frames
            if at is not None:
                last = min(round(at * video.fps), timeline.frames - 1)
                first = max(0, last - round(PREVIEW_WARMUP_SECONDS * video.fps))
                count = last - first + 1
            self.log(
                f"{len(notes)} notas, {timeline.duration:.2f} s, primera nota en {timeline.first_note:.3f} s; "
                f"MIDIVisualizer dibuja {count} cuadros"
            )
            drawing = dict(
                style=style, video=video, preroll=timeline.preroll, first=first, count=count, workdir=work
            )
            if at is not None:
                frames = self.tools.visualizer.render(notes, pedals, **drawing)
                output = output_dir / "preview.png"
                self.tools.compositor.still(frames, subtitles=subtitles, at=at, output=output)
                return self._result(piece, output, timeline.duration)
            output = output_dir / f"{piece.directory.name}.mp4"
            self.log(f"componiendo {output}")
            if piece.render.frames == "pipe":
                source = self.tools.visualizer.stream(notes, pedals, **drawing)
            else:
                source = nullcontext(self.tools.visualizer.render(notes, pedals, **drawing))
            with source as frames:
                self.tools.compositor.video(
                    frames, subtitles=subtitles, audio=wav, audio_delay=timeline.audio_delay,
                    fps=video.fps, frame_count=timeline.frames, output=output, render=piece.render,
                )
            cover = draw_thumbnail(self.tools, self.log, piece, played, pressed, output_dir, work)
            return self._result(piece, output, timeline.duration, cover)

    def thumbnail(self, piece: Piece, output_dir: Path) -> RenderResult:
        """Write only the thumbnail, the same one the video gets; the recording is not needed."""
        notes, pedals = self._read(piece)
        with tempfile.TemporaryDirectory() as tmp:
            notes = self._hands(piece, notes)
            cover = draw_thumbnail(self.tools, self.log, piece, notes, pedals, output_dir, Path(tmp))
        return self._result(piece, cover, None, cover)

    def _read(self, piece: Piece) -> tuple[list[Note], list[Pedal]]:
        notes, pedals = self.tools.midi.read(piece.midi)
        if not notes:
            raise ValueError(f"{piece.midi} no tiene notas")
        return notes, pedals

    def _result(
        self, piece: Piece, path: Path, duration: float | None, thumbnail: Path | None = None
    ) -> RenderResult:
        return RenderResult(
            path, duration, piece.title, piece.composer, piece.pianist, tuple(self.warnings), thumbnail
        )

    def _audio(self, piece: Piece, notes: list[Note], wav: Path) -> AudioAlignment:
        """Write the audio as WAV and say where the MIDI falls inside it."""
        settings = piece.audio
        if settings.source == "synth":
            if settings.offset is not None or settings.scale is not None:
                self._warn("audio.offset y audio.scale se ignoran con el audio sintetizado")
            self.log("sintetizando audio con FluidSynth")
            self.tools.audio.synthesize(piece.midi, settings.soundfont, wav)
            return AudioAlignment(0.0, 1.0, 1.0)

        source = piece.directory / settings.file
        self.log(f"usando el audio {source}")
        self.tools.audio.decode(source, wav)
        if settings.offset is not None:
            scale = 1.0 if settings.scale is None else settings.scale
            self.log(f"desfase manual {settings.offset:+.3f} s, escala {scale:.6f}")
            return AudioAlignment(settings.offset, scale, 1.0)

        alignment = estimate_alignment(self.tools.audio.samples(wav), notes)
        drift = (alignment.scale - 1) * (notes[-1].onset - notes[0].onset)
        self.log(
            f"alineación de audio: desfase {alignment.offset:+.3f} s, escala {alignment.scale:.6f} "
            f"(deriva {drift * 1000:+.0f} ms en la pieza), confianza {alignment.confidence:.2f}"
        )
        for window in alignment.windows:
            self.log(
                f"  ventana {window.start:.1f}-{window.end:.1f} s: correlación {window.correlation:.2f}, "
                f"residuo {window.residual * 1000:+.1f} ms"
            )
        for warning in alignment.warnings:
            self._warn(warning)
        return alignment

    def _hands(self, piece: Piece, notes: list[Note], scale: float = 1.0) -> list[Note]:
        """Apply `style.hands`: the split mode, then the manual sections."""
        if piece.style.split == "off":
            return single_hand(notes)
        return override_hands(self._split(piece, notes), piece.style.sections, scale)

    def _split(self, piece: Piece, notes: list[Note]) -> list[Note]:
        """The score when it can be used, else what `split` says."""
        split = piece.style.split
        fallback = {
            "pitch": "manos separadas por altura (debajo del do central, izquierda)",
            "smart": "manos estimadas a partir de lo tocado",
        }.get(split, "sin separar manos: todas las notas en un solo color")

        def assign(known: dict[int, str]) -> list[Note]:
            return assign_channels(notes, smart_hands(notes, known) if split == "smart" else known)

        if piece.score is None:
            problem = "la pieza no declara partitura"
        else:
            try:
                if hands := self.tools.matcher.match(piece.score, piece.midi, notes):
                    return assign(hands)
                problem = "no se pudo usar la partitura (ninguna nota emparejada)"
            except ValueError as error:
                problem = f"no se pudo usar la partitura ({error})"
        self._warn(f"{problem}; {fallback}")
        return single_hand(notes) if split == "auto" else assign({})
