import pytest

from piano_video.domain.hands import assign_channels, release_before_restrike
from piano_video.domain.notes import LEFT, RIGHT, Note


def note(onset, pitch, duration=0.5):
    return Note(onset, duration, pitch, 80)


def test_right_hand_is_channel_0_and_left_is_channel_1():
    notes = [note(0, 72), note(0, 48)]
    assert [n.channel for n in assign_channels(notes, {})] == [RIGHT, LEFT] == [0, 1]


def test_the_score_match_wins_over_the_pitch():
    notes = [note(0, 72), note(0, 48)]
    assert [n.channel for n in assign_channels(notes, {0: "left", 1: "right"})] == [LEFT, RIGHT]


def test_middle_c_and_above_is_the_right_hand_when_unmatched():
    assert [n.channel for n in assign_channels([note(0, 59), note(0, 60)], {})] == [LEFT, RIGHT]


def test_a_restruck_key_is_released_just_before():
    first, second = release_before_restrike([note(0.0, 60, 1.0), note(0.5, 60)], gap=0.03)
    assert first.duration == pytest.approx(0.47)
    assert second.duration == 0.5


def test_release_keeps_a_positive_duration_and_ignores_other_pitches():
    first, *_ = release_before_restrike([note(0.0, 60, 1.0), note(0.01, 60)], gap=0.03)
    assert 0 < first.duration <= 0.01
    assert release_before_restrike([note(0, 60, 1.0), note(0.5, 62)], gap=0.03)[0].duration == 1.0
