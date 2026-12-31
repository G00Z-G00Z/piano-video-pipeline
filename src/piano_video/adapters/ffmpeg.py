"""Everything done with ffmpeg: audio preparation and the final composition."""

import math
import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from piano_video.adapters import process
from piano_video.application.ports import RawFrames
from piano_video.domain.errors import ConfigError
from piano_video.domain.settings import RenderSettings
from piano_video.domain.thumbnail import HEIGHT, WIDTH

PEAK_TARGET = -1.0  # dBTP
_FFMPEG = ["ffmpeg", "-y", "-loglevel", "error"]
# frames come as RGB; convert explicitly to BT.709 limited range and say so in the file
_TO_BT709 = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"


def gain_for_peak(peak: float) -> float:
    """Constant gain (dB) that puts the true peak at PEAK_TARGET; silence gets none."""
    return PEAK_TARGET - peak if math.isfinite(peak) else 0.0


def true_peak(audio: Path) -> float:
    """True peak of an audio file in dBTP (-inf for silence)."""
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(audio), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    found = re.findall(r"Peak:\s+(-?inf|-?[\d.]+) dBFS", result.stderr)
    if result.returncode != 0 or not found:
        raise RuntimeError(f"ffmpeg no pudo medir el pico de {audio}")
    return float(found[-1])


def decode(audio: Path, wav: Path, sample_rate: int = 48000) -> None:
    """Decode any format ffmpeg knows to a stereo WAV."""
    process.run([*_FFMPEG, "-i", str(audio), "-vn", "-ac", "2", "-ar", str(sample_rate), "-c:a", "pcm_s16le", str(wav)])


def seconds(wav: Path) -> float:
    with wave.open(str(wav), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def read_samples(audio: Path, sample_rate: int) -> np.ndarray:
    """Mono float samples, for analysis."""
    raw = process.run(
        [*_FFMPEG, "-i", str(audio), "-vn", "-ac", "1", "-ar", str(sample_rate), "-f", "f32le", "-"]
    ).stdout
    return np.frombuffer(raw, dtype=np.float32)


def _place_audio(source: Path, target: Path, delay: float, duration: float) -> None:
    """Delay the audio (or trim its start) and pad it with silence to `duration`.
    Its own start and end get a short fade to avoid clicks."""
    length = seconds(source)
    filters = [f"afade=t=out:st={max(0.0, length - 0.25):.6f}:d=0.25"]
    if delay < 0:
        filters += [f"atrim=start={-delay:.6f}", "asetpts=PTS-STARTPTS"]
    filters.append("afade=t=in:d=0.02")
    if delay > 0:
        filters.append(f"adelay=delays={round(delay * 48000)}S:all=1")
    filters.append(f"apad=whole_dur={duration:.6f}")
    process.run(
        [*_FFMPEG, "-i", str(source), "-af", ",".join(filters), "-t", f"{duration:.6f}",
         "-ar", "48000", "-c:a", "pcm_s16le", str(target)]
    )


def _raw_input(frames: RawFrames) -> list[str]:
    return [
        "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", f"{frames.width}x{frames.height}",
        "-framerate", str(frames.fps), "-i", "pipe:0",
    ]


def _write(command: list[str], output: Path, cwd: Path, frames: Path | RawFrames | None = None) -> None:
    """Run ffmpeg into a temporary file that replaces `output` only on success.

    `frames` being drawn are read from stdin and checked before the file is replaced.
    """
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=f".{output.stem}-", suffix=output.suffix, dir=output.parent)
    os.close(handle)
    partial = Path(name).resolve()
    try:
        streamed = frames is not None and not isinstance(frames, Path)
        process.run([*command, str(partial)], cwd=cwd, **({"stdin": frames.fd} if streamed else {}))
        if streamed:
            frames.check()
        partial.chmod(0o644)
        os.replace(partial, output)
    finally:
        partial.unlink(missing_ok=True)


def _codec(render: RenderSettings) -> list[str]:
    if render.encoder == "nvenc":
        return [
            "-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-profile:v", "high",
            "-rc", "vbr", "-cq", str(render.nvenc_cq), "-b:v", "0", "-spatial-aq", "1", "-bf", "3",
        ]
    return ["-c:v", "libx264", "-preset", render.preset, "-crf", "18"]


def check_encoder(render: RenderSettings) -> None:
    """Encode a few frames, so a missing NVENC is reported before the drawing starts."""
    if render.encoder != "nvenc":
        return
    try:
        process.run([
            *_FFMPEG, "-f", "lavfi", "-i", "color=size=256x256:duration=0.1", *_codec(render), "-f", "null", "-",
        ])
    except RuntimeError as error:
        raise ConfigError(
            'render.encoder = "nvenc": NVENC no está disponible. Necesita una GPU NVIDIA y pedirla con '
            f'--gpu nvidia (o compose.gpu-nvidia.yaml); si no, usa render.encoder = "x264". Detalle: {error}'
        ) from error


def compose_video(
    frames: Path | RawFrames, *, subtitles: Path, audio: Path, audio_delay: float, fps: int, frame_count: int,
    output: Path, render: RenderSettings, log=print,
) -> None:
    """Draw the text on the frames and mux them with the audio at a constant gain."""
    duration = frame_count / fps
    placed = subtitles.parent / "placed.wav"
    _place_audio(audio, placed, audio_delay, duration)
    gain = gain_for_peak(true_peak(placed))
    log(f"ganancia constante de audio: {gain:+.2f} dB")
    _write(
        [
            *_FFMPEG,
            *(
                ["-framerate", str(fps), "-pattern_type", "glob", "-i", str(frames.resolve() / "*.png")]
                if isinstance(frames, Path)
                else _raw_input(frames)
            ),
            "-i", str(placed.resolve()),
            "-map", "0:v", "-map", "1:a",
            # the subtitle file is named relative to cwd, so no filter escaping is needed
            "-vf", f"format=rgb24,ass={subtitles.name},{_TO_BT709}",
            *_codec(render),
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            # constant gain only: the recording's dynamics are left as played
            "-af", f"volume={gain:.2f}dB", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{duration:.6f}", "-movflags", "+faststart",
        ],
        output,
        cwd=subtitles.parent,
        frames=frames,
    )


def compose_still(frames: Path, *, subtitles: Path, at: float, output: Path) -> None:
    """The last rendered frame with the text of video second `at`."""
    last = sorted(frames.glob("*.png"))[-1]
    _write(
        [*_FFMPEG, "-i", str(last.resolve()), "-vf", f"format=rgb24,setpts=PTS+{at:.6f}/TB,ass={subtitles.name}",
         "-frames:v", "1"],
        output,
        cwd=subtitles.parent,
    )


def compose_thumbnail(frames: Path | RawFrames, *, subtitles: Path, output: Path) -> None:
    """The last rendered frame at thumbnail size, with the cover text, as a JPEG.

    At 1280x720 and this quality the file stays far below YouTube's 2 MB.
    """
    if isinstance(frames, Path):
        source, pick = ["-i", str(sorted(frames.glob("*.png"))[-1].resolve())], ""
    else:
        source, pick = _raw_input(frames), f"select=eq(n\\,{frames.count - 1}),setpts=0,"
    _write(
        [*_FFMPEG, *source, "-vf",
         f"{pick}format=rgb24,scale={WIDTH}:{HEIGHT}:flags=lanczos,ass={subtitles.name},format=yuvj420p",
         "-frames:v", "1", "-update", "1", "-q:v", "2"],
        output,
        cwd=subtitles.parent,
        frames=frames,
    )
