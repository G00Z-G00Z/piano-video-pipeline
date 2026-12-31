"""A streamed drawing that fails must never pass for a finished video."""

import subprocess
import sys

import pytest

from piano_video.adapters.midivisualizer import RawFrames


def frames(tmp_path, output: str, code: int = 0, count: int = 3) -> RawFrames:
    log = tmp_path / "visualizer.log"
    log.write_text(output, encoding="utf-8")
    drawing = subprocess.Popen([sys.executable, "-c", f"raise SystemExit({code})"])
    return RawFrames(-1, 4, 4, 60, count, drawing, log)


def test_a_complete_export_passes(tmp_path):
    frames(tmp_path, "Processing frame 1/3.\rProcessing frame 3/3.\n[EXPORT]: Export took 1s.\n").check()


@pytest.mark.parametrize(
    "output, code",
    [
        ("Processing frame 1/3.\n", 0),  # stopped before the end
        ("Processing frame 1/2.\n[EXPORT]: Export took 1s.\n", 0),  # fewer frames than asked
        ("Processing frame 1/3.\n[EXPORT]: Export took 1s.\n", 3),
    ],
)
def test_an_incomplete_export_is_an_error(tmp_path, output, code):
    with pytest.raises(RuntimeError, match="MIDIVisualizer"):
        frames(tmp_path, output, code).check()
