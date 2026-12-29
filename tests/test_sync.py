import numpy as np

from piano_video.sync import TimeMap, build_time_map


def test_chord_notes_collapse_to_one_anchor():
    # three notes of a chord at score q=0 played slightly spread
    tmap = build_time_map(
        score_onsets=[0.0, 0.0, 0.0, 1.0],
        perf_onsets=[2.00, 2.02, 2.04, 2.50],
    )
    assert tmap.perf_times.tolist() == [2.02, 2.50]
    assert tmap.score_positions.tolist() == [0.0, 1.0]


def test_interpolates_between_anchors_and_clamps_outside():
    tmap = TimeMap(np.array([2.0, 3.0]), np.array([0.0, 2.0]))
    assert tmap.score_at(2.5) == 1.0
    assert tmap.score_at(0.0) == 0.0
    assert tmap.score_at(10.0) == 2.0


def test_drops_anchors_that_go_back_in_time():
    tmap = build_time_map(
        score_onsets=[0.0, 1.0, 2.0, 3.0],
        perf_onsets=[1.0, 2.0, 1.5, 3.0],
    )
    assert np.all(np.diff(tmap.perf_times) > 0)
    assert tmap.score_positions.tolist() == [0.0, 1.0, 3.0]


def test_needs_two_anchors():
    import pytest

    with pytest.raises(ValueError):
        build_time_map(score_onsets=[0.0], perf_onsets=[1.0])


def test_align_rejects_scores_with_several_parts(tmp_path):
    import pytest

    from piano_video.sync import align

    part = (
        '<score-part id="{p}"><part-name>{p}</part-name></score-part>'
    )
    measure = (
        '<part id="{p}"><measure number="1"><attributes><divisions>1</divisions>'
        "<time><beats>4</beats><beat-type>4</beat-type></time></attributes>"
        '<note id="{p}n1"><pitch><step>C</step><octave>4</octave></pitch>'
        "<duration>4</duration><type>whole</type></note></measure></part>"
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?><score-partwise version="3.1"><part-list>'
        + part.format(p="P1") + part.format(p="P2")
        + "</part-list>" + measure.format(p="P1") + measure.format(p="P2")
        + "</score-partwise>"
    )
    score = tmp_path / "two.musicxml"
    score.write_text(xml, encoding="utf-8")
    with pytest.raises(ValueError, match="part"):
        align(score, tmp_path / "unused.mid")
