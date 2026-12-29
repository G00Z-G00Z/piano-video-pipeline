from piano_video.video import frame_count, run_lengths


def test_run_lengths_groups_repeated_states():
    assert run_lengths(["a", "a", "b", "b", "b", "a"]) == [("a", 2), ("b", 3), ("a", 1)]
    assert run_lengths([]) == []


def test_frame_count_rounds_up():
    assert frame_count(duration=2.0, fps=30) == 60
    assert frame_count(duration=2.01, fps=30) == 61


import sys

import numpy as np
import pytest

from piano_video import video

FAIL = "import sys; sys.stderr.write('encoder exploded'); sys.exit(3)"
COPY = "import shutil, sys; shutil.copyfileobj(sys.stdin.buffer, open(sys.argv[-1], 'wb'))"


def fake_encoder(monkeypatch, script):
    monkeypatch.setattr(
        video, "_command", lambda audio, output, *rest: [sys.executable, "-c", script, str(output)]
    )


def frames(count, width=64, height=64):
    for _ in range(count):
        yield np.zeros((height, width, 3), dtype=np.uint8)


def test_encode_failure_keeps_previous_output(tmp_path, monkeypatch):
    fake_encoder(monkeypatch, FAIL)
    output = tmp_path / "piece.mp4"
    output.write_bytes(b"good")
    with pytest.raises(RuntimeError, match="encoder exploded") as error:
        video.encode(frames(200), tmp_path / "a.wav", output, 64, 64, 30, 1.0)
    assert "3" in str(error.value)
    assert output.read_bytes() == b"good"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["piece.mp4"]


def test_frame_error_kills_encoder_and_cleans_up(tmp_path, monkeypatch):
    fake_encoder(monkeypatch, COPY)
    output = tmp_path / "piece.mp4"
    output.write_bytes(b"good")

    def broken():
        yield from frames(2)
        raise ValueError("bad frame")

    with pytest.raises(ValueError, match="bad frame"):
        video.encode(broken(), tmp_path / "a.wav", output, 64, 64, 30, 1.0)
    assert output.read_bytes() == b"good"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["piece.mp4"]


def test_encode_success_replaces_output(tmp_path, monkeypatch):
    fake_encoder(monkeypatch, COPY)
    output = tmp_path / "piece.mp4"
    output.write_bytes(b"old")
    video.encode(frames(3, 4, 4), tmp_path / "a.wav", output, 4, 4, 30, 1.0)
    assert output.stat().st_size == 3 * 4 * 4 * 3
    assert sorted(p.name for p in tmp_path.iterdir()) == ["piece.mp4"]


def test_gain_brings_the_peak_to_minus_one_dbtp():
    assert video.gain_for_peak(-9.5) == pytest.approx(8.5)
    assert video.gain_for_peak(0.3) == pytest.approx(-1.3)
    assert video.gain_for_peak(float("-inf")) == 0.0


def test_audio_filter_is_a_constant_gain(tmp_path):
    command = video._command(tmp_path / "a.wav", tmp_path / "o.mp4", 4, 4, 30, 1.0, 8.5)
    assert command[command.index("-af") + 1] == "volume=8.50dB,aresample=48000"
