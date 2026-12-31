"""The moment the thumbnail shows and the size of its text."""

import pytest

from piano_video.domain.notes import Note
from piano_video.domain.settings import TextStyle
from piano_video.domain.thumbnail import MIN_TITLE_SIZE, busiest_time, layout_cover

KEYS = (21, 108)
FALL, FPS = 3.0, 60


def notes(*onsets, pitch=60, duration=0.25):
    return [Note(onset, duration, pitch, 80) for onset in onsets]


def on_screen(played, time):
    return sum(1 for n in played if n.onset <= time + FALL and n.onset + n.duration > time)


def test_it_picks_the_moment_with_the_most_notes_on_screen():
    played = notes(1.0, 5.0, 10.0, 10.3, 10.6, 10.9, 20.0)
    moment = busiest_time(played, FALL, KEYS, FPS)
    assert on_screen(played, moment) == 4
    assert moment == pytest.approx(round(moment * FPS) / FPS)  # on a frame


def test_among_equally_full_moments_it_prefers_keys_down():
    played = notes(10.0, 10.3, 10.6)
    moment = busiest_time(played, FALL, KEYS, FPS)
    assert any(n.onset <= moment < n.onset + n.duration for n in played)


def test_a_note_can_be_seen_before_it_is_played():
    # a single note: any moment with it on screen is good
    moment = busiest_time(notes(0.0), FALL, KEYS, FPS)
    assert -FALL < moment < 0.25


def test_notes_off_the_keyboard_do_not_count():
    played = notes(1.0, 1.1, 1.2, pitch=10) + notes(30.0, pitch=60)
    assert busiest_time(played, FALL, KEYS, FPS) > 25


def test_with_no_note_on_the_keyboard_any_note_frame_will_do():
    played = notes(5.0, pitch=10)
    assert 5.0 - FALL < busiest_time(played, FALL, KEYS, FPS) < 5.25


def layout(title, pianist="Ana"):
    return layout_cover(title, "Burgmüller", pianist, TextStyle(), 0.2)


def test_the_text_is_bigger_than_on_the_video():
    cover = layout("Arabesque")
    assert (cover.title_size, cover.composer_size, cover.pianist_size) == (150, 67, 48)
    assert cover.center == 288  # the middle of the area above the keyboard


@pytest.mark.parametrize(
    "title",
    ["Variaciones sobre un tema de una canción popular francesa en do mayor " * 2, "Donaudampfschifffahrtsgesellschaft"],
)
def test_a_long_title_shrinks(title):
    assert MIN_TITLE_SIZE <= layout(title).title_size < 150
