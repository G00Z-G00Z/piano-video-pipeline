import subprocess

import mido
import pytest

from piano_video.adapters import fluidsynth, process
from piano_video.adapters.ffmpeg import check_encoder, gain_for_peak
from piano_video.adapters.midi import read_midi, write_midi
from piano_video.adapters.score import match_hands
from piano_video.domain.errors import ConfigError
from piano_video.domain.notes import LEFT, Note, Pedal
from piano_video.domain.settings import RenderSettings


def test_midi_round_trip_keeps_times_channels_and_pedal(tmp_path):
    path = tmp_path / "a.mid"
    notes = [Note(1.0, 0.5, 60, 70, LEFT), Note(1.25, 1.0, 72, 90)]
    write_midi(path, notes, [Pedal(1.1, 127)])
    read, pedals = read_midi(path)
    assert [(round(n.onset, 3), round(n.duration, 3), n.pitch, n.channel) for n in read] == [
        (1.0, 0.5, 60, 1), (1.25, 1.0, 72, 0)
    ]
    assert [(round(p.time, 3), p.value) for p in pedals] == [(1.1, 127)]


def test_reading_follows_tempo_changes(tmp_path):
    path = tmp_path / "t.mid"
    midi = mido.MidiFile(ticks_per_beat=100)
    track = midi.add_track()
    track.append(mido.MetaMessage("set_tempo", tempo=1_000_000, time=0))
    track.append(mido.Message("note_on", note=60, velocity=50, time=100))
    track.append(mido.Message("note_on", note=60, velocity=0, time=50))
    midi.save(path)
    (note,), _ = read_midi(path)
    assert (note.onset, note.duration) == pytest.approx((1.0, 0.5))


def test_a_failing_tool_reports_its_stderr(tmp_path, monkeypatch):
    soundfont = tmp_path / "piano.sf2"
    soundfont.write_bytes(b"")

    def fail(command, **kwargs):
        raise subprocess.CalledProcessError(1, command, stderr=b"fluidsynth: bad soundfont\n")

    monkeypatch.setattr(process.shutil, "which", lambda _: "/usr/bin/fluidsynth")
    monkeypatch.setattr(process.subprocess, "run", fail)
    with pytest.raises(RuntimeError, match="bad soundfont"):
        fluidsynth.synthesize(tmp_path / "a.mid", soundfont, tmp_path / "a.wav")


def test_gain_brings_the_peak_to_minus_one_dbtp():
    assert gain_for_peak(-9.5) == pytest.approx(8.5)
    assert gain_for_peak(0.3) == pytest.approx(-1.3)
    assert gain_for_peak(float("-inf")) == 0.0


def test_a_score_that_cannot_be_read_is_a_value_error(tmp_path):
    score = tmp_path / "score.musicxml"
    score.write_text("<score-partwise><part>", encoding="utf-8")
    with pytest.raises(ValueError, match="no se pudo leer"):
        match_hands(score, tmp_path / "a.mid", [])


def test_an_unavailable_nvenc_is_a_clear_configuration_error(monkeypatch):
    def fail(command, **kwargs):
        raise subprocess.CalledProcessError(1, command, stderr=b"Cannot load libnvidia-encode.so.1\n")

    monkeypatch.setattr(process.shutil, "which", lambda _: "/usr/bin/ffmpeg")
    monkeypatch.setattr(process.subprocess, "run", fail)
    with pytest.raises(ConfigError, match="NVENC no está disponible.*libnvidia-encode"):
        check_encoder(RenderSettings(encoder="nvenc"))
    check_encoder(RenderSettings())  # x264 needs no check
