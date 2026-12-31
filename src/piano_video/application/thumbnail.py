"""Draw the thumbnail: the busiest frame of the notes with the cover text in front."""

from collections.abc import Callable, Sequence
from contextlib import nullcontext
from pathlib import Path

from piano_video.application.ports import Tools
from piano_video.domain.hands import release_before_restrike
from piano_video.domain.notes import Note, Pedal
from piano_video.domain.settings import Piece, VideoFormat
from piano_video.domain.thumbnail import FRAME_HEIGHT, FRAME_WIDTH, busiest_time, layout_cover
from piano_video.domain.timeline import fall_seconds

# frames drawn before the chosen one, so it has its flashes and particles
WARMUP_SECONDS = 3.0


def draw_thumbnail(
    tools: Tools, log: Callable[[str], None], piece: Piece, notes: Sequence[Note], pedals: Sequence[Pedal],
    output_dir: Path, workdir: Path,
) -> Path:
    """Write `<piece>.jpg`. `notes` have their hands and are on the MIDI clock."""
    style = piece.style
    keyboard = style.visualizer["keyboard-size"]
    video = VideoFormat(FRAME_WIDTH, FRAME_HEIGHT, piece.video.fps)
    notes = release_before_restrike(notes)
    moment = busiest_time(
        notes, fall_seconds(keyboard, style.visualizer["time-scale"]),
        (style.visualizer["min-key"], style.visualizer["max-key"]), video.fps,
    )
    subtitles = workdir / "cover.ass"
    tools.text.write_cover(
        layout_cover(piece.title, piece.composer, piece.pianist, style.text, keyboard), style, subtitles
    )
    warmup = round(WARMUP_SECONDS * video.fps)
    drawing = workdir / "thumbnail"
    drawing.mkdir()
    log(f"miniatura: el segundo {moment:.2f} del MIDI; MIDIVisualizer dibuja {warmup + 1} cuadros")
    options = dict(
        style=style, video=video, preroll=warmup / video.fps - moment, first=0, count=warmup + 1, workdir=drawing
    )
    if piece.render.frames == "pipe":
        source = tools.visualizer.stream(notes, pedals, **options)
    else:
        source = nullcontext(tools.visualizer.render(notes, pedals, **options))
    output = output_dir / f"{piece.directory.name}.jpg"
    with source as frames:
        tools.compositor.thumbnail(frames, subtitles=subtitles, output=output)
    return output
