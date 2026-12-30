import pytest

from piano_video.domain.narration import Card
from piano_video.domain.notes import Note
from piano_video.domain.overlay import build_overlay, free_widths
from piano_video.domain.settings import CardStyle, TextStyle, VideoFormat

VIDEO = VideoFormat(1920, 1080, 60)


def overlay(pitches=(45, 93), cards=(), pianist="Ana", keyboard=0.2, keys=(21, 108)):
    notes = [Note(1.0, 0.5, p, 80) for p in pitches]
    return build_overlay(
        notes, VIDEO, TextStyle(), CardStyle(), "T", "C", pianist, cards, 6.5, 40.0, keyboard, keys
    )


def test_free_width_on_each_side_of_the_played_range():
    left, right = free_widths([45, 93], 1920, (21, 108))
    assert 500 < left < 530
    assert 320 < right < 340


def test_cards_sit_outside_the_played_keys_and_above_the_keyboard():
    cards = (Card(0, 6, "left", "Hola", "Hi"), Card(8, 14, "right", "Hola", "Hi"))
    left, right = overlay(cards=cards).cards
    free_left, free_right = free_widths([45, 93], 1920, (21, 108))
    assert left.x >= 0 and left.x + left.width <= free_left
    assert right.x >= 1920 - free_right and right.x + right.width <= 1920
    assert 0 < left.y < left.bottom <= 1080 * 0.8
    assert (left.start, left.end) == (6.5, 12.5)


def test_a_side_without_room_is_an_error():
    with pytest.raises(ValueError, match="right"):
        overlay(pitches=(21, 108), cards=(Card(0, 6, "right", "Hola", "Hi"),))


def test_a_word_wider_than_the_card_is_an_error():
    with pytest.raises(ValueError, match="palabra"):
        overlay(cards=(Card(0, 9, "left", "x" * 60, "Hi"),))


def test_a_card_too_tall_for_the_space_above_the_keyboard_is_an_error():
    with pytest.raises(ValueError, match="alta"):
        overlay(cards=(Card(0, 90, "left", "palabra " * 120, "Hi"),))


def test_credit_takes_a_corner_outside_the_played_keys():
    assert overlay().credit.side == "right"
    assert overlay(pitches=(45, 108)).credit.side == "left"
    assert overlay(pitches=(21, 108)).credit is None
    assert overlay(pianist="").credit is None


def test_title_ends_before_notes_reach_the_screen():
    assert overlay().title.end == 3.5
