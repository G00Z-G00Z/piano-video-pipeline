"""What the use cases need from the outside world."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from piano_video.domain.notes import Note, Pedal
from piano_video.domain.overlay import Overlay
from piano_video.domain.publishing import VideoMetadata
from piano_video.domain.settings import Style, VideoFormat


class Midi(Protocol):
    def read(self, path: Path) -> tuple[list[Note], list[Pedal]]: ...


class Audio(Protocol):
    def synthesize(self, midi: Path, soundfont: Path, wav: Path) -> None: ...
    def decode(self, source: Path, wav: Path) -> None: ...
    def seconds(self, wav: Path) -> float: ...
    def samples(self, wav: Path): ...  # mono, at domain.alignment.SAMPLE_RATE


class HandMatcher(Protocol):
    def match(self, score: Path, midi: Path, notes: Sequence[Note]) -> dict[int, str]: ...


class Visualizer(Protocol):
    def render(
        self, notes: Sequence[Note], pedals: Sequence[Pedal], *, style: Style, video: VideoFormat,
        preroll: float, first: int, count: int, workdir: Path,
    ) -> Path: ...


class TextWriter(Protocol):
    def write(self, overlay: Overlay, video: VideoFormat, style: Style, path: Path) -> None: ...


class Compositor(Protocol):
    def video(
        self, frames: Path, *, subtitles: Path, audio: Path, audio_delay: float, fps: int,
        frame_count: int, output: Path,
    ) -> None: ...
    def still(self, frames: Path, *, subtitles: Path, at: float, output: Path) -> None: ...


@dataclass(frozen=True)
class Uploaded:
    video_id: str
    privacy: str  # what YouTube says it applied


class Uploader(Protocol):
    def upload(self, video: Path, metadata: VideoMetadata) -> Uploaded: ...
    def set_thumbnail(self, video_id: str, image: Path) -> None: ...


class UploadLog(Protocol):
    def entries(self) -> list[dict]: ...
    def append(self, entry: dict) -> None: ...
    def digest(self, video: Path) -> str: ...


@dataclass(frozen=True)
class Tools:
    midi: Midi
    audio: Audio
    matcher: HandMatcher
    visualizer: Visualizer
    text: TextWriter
    compositor: Compositor
