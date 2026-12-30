import numpy as np
import pytest

from piano_video.domain.notes import Note
from piano_video.domain.alignment import SAMPLE_RATE, AlignmentError, estimate_alignment


def make_notes(count: int = 120, seed: int = 1) -> list[Note]:
    rng = np.random.default_rng(seed)
    onsets = 1.0 + np.cumsum(rng.uniform(0.2, 0.7, count))
    pitches = rng.integers(48, 84, count)
    return [Note(float(t), 0.2, int(p), 80) for t, p in zip(onsets, pitches)]


def synth(notes, offset: float = 0.0, scale: float = 1.0, lead: float = 1.0) -> np.ndarray:
    """Decaying sine tones at the (scaled and shifted) note onsets, plus faint noise."""
    end = max(n.onset for n in notes) * scale + offset + lead + 1.0
    samples = np.random.default_rng(0).normal(0, 1e-4, int(end * SAMPLE_RATE))
    length = int(0.4 * SAMPLE_RATE)
    t = np.arange(length) / SAMPLE_RATE
    for note in notes:
        start = round((note.onset * scale + offset) * SAMPLE_RATE)
        tone = 0.2 * np.sin(2 * np.pi * 440 * 2 ** ((note.pitch - 69) / 12) * t) * np.exp(-t / 0.12)
        chunk = samples[max(start, 0) : start + length]
        chunk += tone[-min(start, 0) :][: len(chunk)]
    return samples


@pytest.mark.parametrize("offset", [0.0, 3.217, -0.75])
def test_recovers_start_offset(offset):
    notes = make_notes()
    result = estimate_alignment(synth(notes, offset=offset), notes)
    assert result.offset == pytest.approx(offset, abs=0.015)
    assert result.scale == pytest.approx(1.0, abs=0.0005)
    assert not result.warnings
    assert result.confidence > 0.5


def test_recovers_clock_drift():
    notes = make_notes()
    result = estimate_alignment(synth(notes, offset=1.5, scale=1.004), notes)
    assert result.scale == pytest.approx(1.004, abs=0.0005)
    mid = notes[len(notes) // 2].onset
    assert result.to_audio(mid) == pytest.approx(mid * 1.004 + 1.5, abs=0.015)
    assert len(result.windows) >= 3


def test_rejects_a_different_take():
    with pytest.raises(AlignmentError):
        estimate_alignment(synth(make_notes(seed=2)), make_notes(seed=1))


def test_rejects_same_piece_with_other_timing():
    notes = make_notes()
    rng = np.random.default_rng(5)
    gaps = np.diff([0.0] + [n.onset for n in notes]) * rng.uniform(0.85, 1.15, len(notes))
    other = [Note(float(t), 0.2, n.pitch, n.velocity) for t, n in zip(np.cumsum(gaps), notes)]
    with pytest.raises(AlignmentError):
        estimate_alignment(synth(other), notes)


def test_silent_audio_is_an_error():
    with pytest.raises(AlignmentError):
        estimate_alignment(np.zeros(SAMPLE_RATE * 20), make_notes())
