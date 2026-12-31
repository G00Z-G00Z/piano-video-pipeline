"""What the render use case needs from the outside world."""

from collections.abc import Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from piano_video.domain.notes import Note, Pedal
from piano_video.domain.overlay import Overlay
from piano_video.domain.settings import RenderSettings, Style, VideoFormat
from piano_video.domain.thumbnail import Cover


class Midi(Protocol):
    def read(self, path: Path) -> tuple[list[Note], list[Pedal]]: ...


class Audio(Protocol):
    def synthesize(self, midi: Path, soundfont: Path, wav: Path) -> None: ...
    def decode(self, source: Path, wav: Path) -> None: ...
    def seconds(self, wav: Path) -> float: ...
    def samples(self, wav: Path): ...  # mono, at domain.alignment.SAMPLE_RATE


class HandMatcher(Protocol):
    def match(self, score: Path, midi: Path, notes: Sequence[Note]) -> dict[int, str]: ...


class RawFrames(Protocol):
    """Frames being drawn right now; they can be read only once."""

    fd: int  # raw RGBA frames, in order
    width: int
    height: int
    fps: int
    count: int

    def check(self) -> None: ...  # raises when the drawing failed; call after reading to the end


class Visualizer(Protocol):
    def render(
        self, notes: Sequence[Note], pedals: Sequence[Pedal], *, style: Style, video: VideoFormat,
        preroll: float, first: int, count: int, workdir: Path,
    ) -> Path: ...  # a folder of PNG files
    def stream(
        self, notes: Sequence[Note], pedals: Sequence[Pedal], *, style: Style, video: VideoFormat,
        preroll: float, first: int, count: int, workdir: Path,
    ) -> AbstractContextManager[RawFrames]: ...


class TextWriter(Protocol):
    def write(self, overlay: Overlay, video: VideoFormat, style: Style, path: Path) -> None: ...
    def write_cover(self, cover: Cover, style: Style, path: Path) -> None: ...


class Compositor(Protocol):
    def check(self, render: RenderSettings) -> None: ...  # ConfigError when the encoder cannot be used
    def video(
        self, frames: Path | RawFrames, *, subtitles: Path, audio: Path, audio_delay: float, fps: int,
        frame_count: int, output: Path, render: RenderSettings,
    ) -> None: ...
    def still(self, frames: Path, *, subtitles: Path, at: float, output: Path) -> None: ...
    def thumbnail(self, frames: Path | RawFrames, *, subtitles: Path, output: Path) -> None: ...


@dataclass(frozen=True)
class Tools:
    midi: Midi
    audio: Audio
    matcher: HandMatcher
    visualizer: Visualizer
    text: TextWriter
    compositor: Compositor
