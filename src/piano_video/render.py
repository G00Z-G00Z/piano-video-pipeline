"""Render a piece folder into an .mp4."""

import math
import tempfile
import wave
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np

from piano_video.audio import Note, decode, pad_wav, read_notes, read_samples, synthesize
from piano_video.audio_sync import SAMPLE_RATE, AudioAlignment, estimate_alignment
from piano_video.config import Piece, pianist
from piano_video.tiles import fall_seconds
from piano_video.video import encode, frame_count, gain_for_peak, run_lengths, true_peak

TAIL_SECONDS = 2.0
LEAD_SECONDS = 3.5  # score mode: silence before the first note
INTRO_SECONDS = 3.5  # tiles mode: opening title card, gone before the first tiles fall
HEADER_RATIO = 0.11
Log = Callable[[str], None]


def render(piece: Piece, output_dir: Path, log: Log = print, at: float | None = None) -> Path:
    """Write the video, or with `at` only the PNG of the frame at that second of the video."""
    settings = piece.settings
    video, info = settings["video"], settings["piece"]
    width, height, fps = video["width"], video["height"], video["fps"]
    midi = piece.directory / info["midi"]
    output = output_dir / f"{piece.directory.resolve().name}.mp4"

    notes = read_notes(midi)
    if not notes:
        raise ValueError(f"{midi} no tiene notas")

    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        alignment = _prepare_audio(piece, notes, wav, log)
        length = _wav_seconds(wav)

        # the video starts before the audio when the first note needs room to fall
        first = alignment.to_audio(min(n.onset for n in notes))
        needed = LEAD_SECONDS
        if video["mode"] == "tiles":
            needed = opening_seconds(fall_seconds(height, fps), piece.narration)
        lead = math.ceil(round(max(0.0, needed - first) * fps, 6)) / fps
        moved = alignment.apply(notes, delay=lead)
        duration = max(lead + length + 0.5, max(n.onset + n.duration for n in moved) + TAIL_SECONDS)
        times = np.arange(frame_count(duration, fps)) / fps
        if at is not None:
            if not 0 <= at < duration:
                raise ValueError(f"--at debe estar entre 0 y {duration:.1f} s")
            times = times[[min(round(at * fps), len(times) - 1)]]
        log(f"{len(notes)} notas, {duration:.1f} s, {len(times)} cuadros, entrada de {lead:.2f} s")

        if video["mode"] == "score":
            if piece.narration:
                log("AVISO: narration.toml solo se muestra en el modo tiles")

            def to_midi(t: float) -> float:
                return alignment.to_midi(t - lead)

            frames = _score_frames(piece, times, width, height, to_midi, log)
        else:
            frames = _tiles_frames(piece, moved, times, alignment, lead, duration, log)

        if at is not None:
            from PIL import Image

            picture = output_dir / "preview.png"
            picture.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(next(iter(frames))).save(picture)
            return picture

        log(f"generando {output}")
        padded = Path(tmp) / "padded.wav"
        pad_wav(wav, padded, lead, duration)
        gain = gain_for_peak(true_peak(padded))
        log(f"ganancia constante de audio: {gain:+.2f} dB")
        encode(frames, padded, output, width, height, fps, duration, gain)
    return output


def opening_seconds(fall: float, cards) -> float:
    """Video time of the first note: after the title card, its tiles have to fall,
    and a narration card that starts before the note must not overlap the title."""
    before_first_note = max([0.0, *(-card.start for card in cards)])
    return INTRO_SECONDS + max(fall, before_first_note)


def _prepare_audio(piece: Piece, notes: list[Note], wav: Path, log: Log) -> AudioAlignment:
    """Write the audio as WAV and say where the MIDI falls inside it."""
    settings = piece.settings["audio"]
    midi = piece.directory / piece.settings["piece"]["midi"]
    if settings["source"] == "synth":
        if "offset" in settings or "scale" in settings:
            log("AVISO: audio.offset y audio.scale se ignoran con el audio sintetizado")
        log("sintetizando audio con FluidSynth")
        synthesize(midi, Path(settings["soundfont"]), wav)
        return AudioAlignment(0.0, 1.0, 1.0)

    source = piece.directory / settings["file"]
    log(f"usando el audio {source}")
    decode(source, wav)
    if "offset" in settings:
        alignment = AudioAlignment(float(settings["offset"]), float(settings.get("scale", 1.0)), 1.0)
        log(f"desfase manual {alignment.offset:+.3f} s, escala {alignment.scale:.6f}")
        return alignment

    alignment = estimate_alignment(read_samples(wav, SAMPLE_RATE), notes)
    drift = (alignment.scale - 1) * (max(n.onset for n in notes) - min(n.onset for n in notes))
    log(
        f"alineación de audio: desfase {alignment.offset:+.3f} s, escala {alignment.scale:.6f} "
        f"(deriva {drift * 1000:+.0f} ms en la pieza), confianza {alignment.confidence:.2f}"
    )
    for window in alignment.windows:
        log(
            f"  ventana {window.start:.1f}-{window.end:.1f} s: correlación {window.correlation:.2f}, "
            f"residuo {window.residual * 1000:+.1f} ms"
        )
    for warning in alignment.warnings:
        log(f"AVISO: {warning}")
    return alignment


def _wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def _align_score(piece: Piece, log: Log):
    """Match the piece's score to its MIDI; returns the tagged MusicXML too."""
    from piano_video.score import add_note_ids
    from piano_video.sync import align

    info = piece.settings["piece"]
    xml = add_note_ids((piece.directory / info["score"]).read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        tagged = Path(tmp) / "score.musicxml"
        tagged.write_text(xml, encoding="utf-8")
        alignment = align(tagged, piece.directory / info["midi"])
    rate = alignment.matched / alignment.perf_notes
    log(
        f"alineación: {alignment.matched} de {alignment.perf_notes} notas tocadas "
        f"({rate:.0%}); la partitura desplegada tiene {alignment.score_notes}"
    )
    return xml, alignment


def _tiles_frames(
    piece: Piece,
    notes: list[Note],
    times: np.ndarray,
    audio: AudioAlignment,
    lead: float,
    duration: float,
    log: Log,
) -> Iterator[np.ndarray]:
    from piano_video.tiles import TilesRenderer, assign_hands

    video, info = piece.settings["video"], piece.settings["piece"]
    hands: dict[str, str] = {}
    beats: list[float] = []
    score = info.get("score")
    if score and (piece.directory / score).is_file():
        try:
            _, alignment = _align_score(piece, log)
        except ValueError as error:
            log(f"AVISO: no se pudo usar la partitura ({error}); manos separadas por altura")
        else:
            hands = alignment.hands
            tmap = alignment.time_map
            quarters = np.arange(np.ceil(tmap.score_positions[0]), tmap.score_positions[-1] + 1)
            seconds = np.interp(quarters, tmap.score_positions, tmap.perf_times)
            beats = [audio.to_audio(float(s)) + lead for s in seconds]
    renderer = TilesRenderer(
        notes, video["width"], video["height"], info["title"], info["composer"],
        hands=assign_hands(notes, hands), beats=beats, fps=video["fps"], duration=duration,
        theme=piece.theme, cards=piece.narration, pianist=pianist(piece), intro=INTRO_SECONDS,
    )
    if renderer.pianist and renderer.credit is None:
        log("AVISO: no hay espacio fuera de las teclas para el crédito permanente")
    return renderer.frames(times)


def _score_frames(
    piece: Piece,
    times: np.ndarray,
    width: int,
    height: int,
    to_midi: Callable[[float], float],
    log: Log,
) -> Iterator[np.ndarray]:
    """Align and engrave now, so errors surface before ffmpeg starts; frames are drawn lazily."""
    from PIL import Image, ImageDraw

    from piano_video.score import ActiveNotes, ScoreEngraver
    from piano_video.text import draw_header

    info = piece.settings["piece"]
    xml, alignment = _align_score(piece, log)

    header_h = round(height * HEADER_RATIO)
    engraver = ScoreEngraver(xml, width, height - header_h)
    active = ActiveNotes(engraver.timemap)
    log(f"partitura en {len(engraver.pages)} páginas")

    tmap = alignment.time_map
    first = tmap.perf_times[0]

    def state_at(t: float):
        if t < first:
            return engraver.state(active.measure_at(0.0), frozenset())
        q = tmap.score_at(t)
        return engraver.state(active.measure_at(q), active.at(q, hold_last=True))

    header = Image.new("RGB", (width, header_h), "white")
    composer = info["composer"]
    if pianist(piece):
        composer = f"{composer} · Piano: {pianist(piece)}"
    draw_header(ImageDraw.Draw(header), width, header_h, info["title"], composer, (30, 30, 30))
    header_pixels = np.asarray(header)

    runs = run_lengths(state_at(to_midi(t)) for t in times)
    log(f"{len(runs)} estados distintos de la partitura")

    def frames() -> Iterator[np.ndarray]:
        for state, count in runs:
            frame = np.concatenate([header_pixels, engraver.image(state)], axis=0)
            for _ in range(count):
                yield frame

    return frames()
