import pytest

from piano_video.domain.hands import (
    HandSection,
    assign_channels,
    override_hands,
    release_before_restrike,
    smart_hands,
)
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


def test_smart_follows_a_hand_across_middle_c():
    # a right hand line that dips under middle C over a held bass note
    notes = [note(0, 36, 3.0)] + [note(t * 0.5, p) for t, p in enumerate([67, 64, 62, 59, 57, 59])]
    hands = smart_hands(notes)
    assert [hands[i] for i in range(len(notes))] == ["left"] + ["right"] * 6


def test_smart_splits_a_chord_no_single_hand_could_reach():
    notes = [note(0.02, 43), note(0, 55), note(0.01, 64), note(0, 72)]
    hands = smart_hands(notes)
    assert [hands[i] for i in range(4)] == ["left", "left", "right", "right"]


def test_smart_keeps_the_known_hands():
    assert smart_hands([note(0, 40)], {0: "right"}) == {0: "right"}
    assert smart_hands([]) == {}


def test_a_section_overrides_the_hands_inside_it_counting_from_the_first_note():
    notes = assign_channels([note(5.0, 62), note(6.0, 62), note(7.0, 62)], {})
    corrected = override_hands(notes, [HandSection(1.0, 2.0, 64)])
    assert [n.channel for n in corrected] == [RIGHT, LEFT, RIGHT]
    assert override_hands(notes, [HandSection(1.5, 2.0, 64)], scale=1.5)[1].channel == LEFT
