"""Render a piece folder into an .mp4."""

import tempfile
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np

from piano_video.audio import read_notes, synthesize
from piano_video.config import Piece
from piano_video.video import encode, frame_count, run_lengths

TAIL_SECONDS = 2.0
HEADER_RATIO = 0.11
Log = Callable[[str], None]


def render(piece: Piece, output_dir: Path, log: Log = print) -> Path:
    settings = piece.settings
    video, info = settings["video"], settings["piece"]
    width, height, fps = video["width"], video["height"], video["fps"]
    midi = piece.directory / info["midi"]
    output = output_dir / f"{piece.directory.resolve().name}.mp4"

    notes = read_notes(midi)
    if not notes:
        raise ValueError(f"{midi} no tiene notas")
    duration = max(n.onset + n.duration for n in notes) + TAIL_SECONDS
    times = np.arange(frame_count(duration, fps)) / fps
    log(f"{len(notes)} notas, {duration:.1f} s, {len(times)} cuadros")

    if video["mode"] == "score":
        frames = _score_frames(piece, times, width, height, log)
    else:
        from piano_video.tiles import TilesRenderer

        frames = TilesRenderer(notes, width, height, info["title"], info["composer"]).frames(times)

    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        log("sintetizando audio con FluidSynth")
        synthesize(midi, Path(settings["audio"]["soundfont"]), wav)
        log(f"generando {output}")
        encode(frames, wav, output, width, height, fps)
    return output


def _score_frames(piece: Piece, times: np.ndarray, width: int, height: int, log: Log) -> Iterator[np.ndarray]:
    """Align and engrave now, so errors surface before ffmpeg starts; frames are drawn lazily."""
    from PIL import Image, ImageDraw

    from piano_video.score import ActiveNotes, ScoreEngraver, add_note_ids
    from piano_video.sync import align
    from piano_video.text import draw_header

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
    draw_header(ImageDraw.Draw(header), width, header_h, info["title"], info["composer"], (30, 30, 30))
    header_pixels = np.asarray(header)

    runs = run_lengths(state_at(t) for t in times)
    log(f"{len(runs)} estados distintos de la partitura")

    def frames() -> Iterator[np.ndarray]:
        for state, count in runs:
            frame = np.concatenate([header_pixels, engraver.image(state)], axis=0)
            for _ in range(count):
                yield frame

    return frames()
