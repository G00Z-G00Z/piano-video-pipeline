"""Run MIDIVisualizer headless: it draws background, keyboard, falling notes and effects."""

import os
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path

from piano_video.adapters import process, virtualgl
from piano_video.adapters.midi import write_midi
from piano_video.domain.notes import Note, Pedal
from piano_video.domain.settings import Style, VideoFormat


def _value(value) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float):
        return f"{value:.6f}".rstrip("0").rstrip(".")  # the parser has no scientific notation
    if isinstance(value, list):
        return " ".join(_value(item) for item in value)
    return str(value)


def _rgb(color: str, scale: float = 1.0, white: float = 0.0) -> list[float]:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return [float(round((c + (1 - c) * white) * scale, 3)) for c in channels]


def _hand_colors(color: str, suffix: str) -> dict:
    return {
        f"color-major{suffix}": _rgb(color),
        f"color-minor{suffix}": _rgb(color, scale=0.75),
        f"color-particles{suffix}": _rgb(color, white=0.35),
        f"color-flashes{suffix}": _rgb(color),
    }


def build_config(visualizer: Mapping, preroll: float, background: str, left: str, right: str) -> str:
    """A MIDIVisualizer 7.3 config file.

    Set 0 (MIDI channel 0, right hand) has keys without suffix; set 1 is `-1`.
    The version must be the first line or the keys are silently ignored.
    """
    options = {
        "quality": "HIGH",
        **_hand_colors(right, ""),
        **_hand_colors(left, "-1"),
        **visualizer,
        "sets-mode": 0,
        "colors-per-set": True,
        "preroll": float(preroll),
        "bg-img-path": background,
        "show-bg-img": True,
    }
    return "".join(["7 3\n", *(f"{key} {_value(value)}\n" for key, value in options.items())])


class MidiVisualizer:
    def __init__(self, log=print, vgl_device: str | None = None):
        self.log, self.vgl_device = log, vgl_device

    def _run_headless(self, command: list[str], video: VideoFormat, home: str):
        """Run an OpenGL program on a virtual screen, on the GPU when a device was asked for."""
        env = {**os.environ, "HOME": home, "XDG_CONFIG_HOME": home, "XDG_DATA_HOME": home}
        return process.run(
            ["xvfb-run", "-a", "-s", f"-screen 0 {video.width}x{video.height}x24",
             *virtualgl.wrap(command, self.vgl_device)],
            env=virtualgl.environment(env, self.vgl_device),
        )

    def _check_gpu(self, video: VideoFormat, home: str) -> None:
        """Fail now rather than draw slowly by software when a GPU was asked for."""
        try:
            info = self._run_headless(["glxinfo", "-B"], video, home)
        except RuntimeError as error:
            raise RuntimeError(f"se pidió dibujar con GPU ({self.vgl_device}) y falló: {error}") from error
        self.log(f"dibujando con GPU: {virtualgl.gpu_renderer(info.stdout.decode(errors='replace'))}")

    def render(
        self,
        notes: Sequence[Note],
        pedals: Sequence[Pedal],
        *,
        style: Style,
        video: VideoFormat,
        preroll: float,
        first: int,
        count: int,
        workdir: Path,
    ) -> Path:
        """Write frames `first` to `first + count - 1` of the video as PNG; returns their folder."""
        width, height, fps = video.width, video.height, video.fps
        frames = workdir / "frames"
        frames.mkdir()
        midi = workdir / "performance.mid"
        write_midi(midi, notes, pedals)
        # the parser splits values on spaces, so the image gets a plain name; any format
        # ffmpeg reads is cropped to fill the frame
        background = workdir / "background.png"
        process.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(style.background), "-vf",
             f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
             "-frames:v", "1", "-pix_fmt", "rgb24", str(background)]
        )
        # video frame 0 of this run is at video second first/fps
        local_preroll = preroll - first / fps
        config = workdir / "visualizer.ini"
        config.write_text(
            build_config(style.visualizer, local_preroll, str(background), style.left, style.right),
            encoding="utf-8",
        )
        end = max(note.onset + note.duration for note in notes)
        # MIDIVisualizer writes ceil((notes end + preroll + postroll) * fps) frames
        postroll = (count - 0.5) / fps - local_preroll - end
        with tempfile.TemporaryDirectory() as home:  # it saves its last settings there
            if self.vgl_device:
                self._check_gpu(video, home)
            result = self._run_headless(
                [
                    "MIDIVisualizer", "--midi", str(midi), "--config", str(config),
                    "--size", str(width), str(height), "--hide-window", "1",
                    "--format", "PNG", "--framerate", str(fps),
                    "--postroll", f"{postroll:.6f}", "--export", str(frames),
                ],
                video, home,
            )
        sizes = [path.stat().st_size for path in frames.glob("*.png")]
        written = len(sizes)
        self.log(f"cuadros temporales: {written} PNG, {sum(sizes) / 1e9:.2f} GB")
        if written < count:
            raise RuntimeError(
                f"MIDIVisualizer escribió {written} de {count} cuadros: "
                f"{process.stderr_tail(result.stderr or result.stdout)}"
            )
        return frames
