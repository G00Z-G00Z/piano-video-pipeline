"""Align a score with a performance and map performance time to score position."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class TimeMap:
    """Monotonic anchors: performance seconds -> score position in quarters."""

    perf_times: np.ndarray
    score_positions: np.ndarray

    def score_at(self, seconds: float) -> float:
        return float(np.interp(seconds, self.perf_times, self.score_positions))


@dataclass(frozen=True)
class Alignment:
    time_map: TimeMap
    matched: int
    score_notes: int
    perf_notes: int
    hands: dict[str, str]  # performance note id -> "right" / "left", from the score staff


def build_time_map(score_onsets, perf_onsets) -> TimeMap:
    """Build anchors from matched note pairs.

    Notes that share a score onset (chords) collapse to one anchor at the
    median performance time. Anchors that would move backwards in time are
    dropped so the map stays monotonic.
    """
    score = np.asarray(score_onsets, dtype=float)
    perf = np.asarray(perf_onsets, dtype=float)
    positions = np.unique(score)
    times = np.array([np.median(perf[score == q]) for q in positions])

    keep_q, keep_t = [], []
    for q, t in zip(positions, times):
        if not keep_t or t > keep_t[-1]:
            keep_q.append(q)
            keep_t.append(t)
    if len(keep_t) < 2:
        raise ValueError("se necesitan al menos dos notas alineadas")
    return TimeMap(np.array(keep_t), np.array(keep_q))


def align(score_xml: Path, midi: Path) -> Alignment:
    """Match score notes (repeats unfolded) to performance notes with Parangonar."""
    import parangonar
    import partitura
    from partitura.score import unfold_part_maximal

    parts = partitura.load_musicxml(str(score_xml)).parts
    if len(parts) != 1:
        raise ValueError(
            f"la partitura tiene {len(parts)} partes; se admite una sola parte de piano con dos pentagramas"
        )
    part = parts[0]
    score_notes = unfold_part_maximal(part).note_array(include_staff=True)
    perf_notes = partitura.load_performance_midi(str(midi)).note_array()
    if len(set(score_notes["id"])) != len(score_notes):
        raise ValueError("las notas de la partitura necesitan id únicos")

    matches = [
        pair
        for pair in parangonar.AutomaticNoteMatcher()(score_notes, perf_notes)
        if pair["label"] == "match"
    ]
    score_q = dict(zip(score_notes["id"], score_notes["onset_quarter"]))
    perf_s = dict(zip(perf_notes["id"], perf_notes["onset_sec"]))
    time_map = build_time_map(
        [score_q[m["score_id"]] for m in matches],
        [perf_s[m["performance_id"]] for m in matches],
    )
    staff = dict(zip(score_notes["id"], score_notes["staff"]))
    hands = {
        str(m["performance_id"]): "left" if staff[m["score_id"]] == 2 else "right" for m in matches
    }
    return Alignment(time_map, len(matches), len(score_notes), len(perf_notes), hands)
