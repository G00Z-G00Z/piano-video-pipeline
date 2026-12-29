"""Frame scheduling and ffmpeg encoding."""

import math
import os
import subprocess
import tempfile
from collections.abc import Hashable, Iterable, Iterator
from pathlib import Path

import numpy as np


def frame_count(duration: float, fps: int) -> int:
    return math.ceil(round(duration * fps, 6))


def run_lengths(states: Iterable[Hashable]) -> list[tuple[Hashable, int]]:
    """Group consecutive equal states so each one is rendered once."""
    runs: list[tuple[Hashable, int]] = []
    for state in states:
        if runs and runs[-1][0] == state:
            runs[-1] = (state, runs[-1][1] + 1)
        else:
            runs.append((state, 1))
    return runs


def _command(audio: Path, output: Path, width: int, height: int, fps: int, duration: float) -> list[str]:
    return [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
        "-r", str(fps), "-i", "-",
        "-i", str(audio),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        # loudnorm can leave timestamp gaps; asetpts renumbers the samples
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,asetpts=N/SR/TB",
        "-c:a", "aac", "-b:a", "192k",
        "-t", f"{duration:.3f}", "-movflags", "+faststart",
        str(output),
    ]


def encode(
    frames: Iterator[np.ndarray],
    audio: Path,
    output: Path,
    width: int,
    height: int,
    fps: int,
    duration: float,
) -> None:
    """Pipe RGB frames to ffmpeg and mux them with loudness-normalized audio.

    ffmpeg writes to a temporary file next to the output, which replaces the
    output only on success; on failure a previous output is left untouched.
    """
    from piano_video.audio import stderr_tail

    output.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=f".{output.stem}-", suffix=output.suffix, dir=output.parent)
    os.close(handle)
    partial = Path(name)
    # stderr goes to a file so a chatty ffmpeg can never block on a full pipe
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(
            _command(audio, partial, width, height, fps, duration), stdin=subprocess.PIPE, stderr=errors
        )
        assert process.stdin is not None

        def failure(message: str) -> RuntimeError:
            errors.seek(0)
            return RuntimeError(f"{message} (código {process.returncode}): {stderr_tail(errors.read())}")

        try:
            try:
                for frame in frames:
                    process.stdin.write(np.ascontiguousarray(frame, dtype=np.uint8).tobytes())
            except BrokenPipeError:
                process.wait()
                raise failure("ffmpeg se cerró antes de recibir todos los cuadros") from None
            try:
                process.stdin.close()
            except BrokenPipeError:
                pass
            if process.wait() != 0:
                raise failure("ffmpeg falló al generar el video")
            os.replace(partial, output)
        except BaseException:
            if process.poll() is None:
                process.kill()
            process.wait()
            partial.unlink(missing_ok=True)
            raise
        finally:
            if process.stdin and not process.stdin.closed:
                try:
                    process.stdin.close()
                except BrokenPipeError:
                    pass
