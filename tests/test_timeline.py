import pytest

from piano_video.domain.narration import Card
from piano_video.domain.timeline import INTRO_SECONDS, TAIL_SECONDS, fall_seconds, plan_timeline


def plan(first=1.0, last_end=50.0, offset=0.0, audio=52.0, cards=(), fall=3.0, fps=60):
    return plan_timeline(first, last_end, offset, audio, cards, fall, fps)


def test_fall_time_follows_keyboard_size_and_time_scale():
    assert fall_seconds(keyboard_size=0.25, time_scale=0.5) == 3.0
    assert fall_seconds(keyboard_size=0.2, time_scale=0.8) == pytest.approx(2.0)


def test_the_title_is_gone_before_the_first_note_reaches_the_screen():
    t = plan(first=1.0, fall=3.0)
    assert t.first_note == pytest.approx(INTRO_SECONDS + 3.0)
    assert t.preroll == pytest.approx(t.first_note - 1.0)


def test_a_card_before_the_first_note_delays_it_past_the_title():
    t = plan(cards=(Card(-5.0, 2.0, "left", "a", "b"),))
    assert t.first_note == pytest.approx(INTRO_SECONDS + 5.0)


def test_preroll_is_a_whole_number_of_frames_and_never_places_the_note_early():
    t = plan(first=1.0123, fps=30)
    assert t.preroll * 30 == pytest.approx(round(t.preroll * 30))
    assert 0 <= t.first_note - (INTRO_SECONDS + 3.0) < 1 / 30


def test_recording_that_starts_after_midi_zero_is_delayed():
    # audio = midi + offset, video = midi + preroll, so the audio starts at preroll - offset
    t = plan(first=2.0, offset=-1.954)
    assert t.audio_delay == pytest.approx(t.preroll + 1.954)


def test_long_silence_in_the_recording_is_trimmed():
    t = plan(first=1.0, offset=20.0, audio=75.0)
    assert t.audio_delay == pytest.approx(t.preroll - 20.0)
    assert t.audio_delay < 0


def test_long_silence_in_the_midi_gives_a_negative_preroll():
    t = plan(first=30.0, last_end=60.0)
    assert t.preroll == pytest.approx(INTRO_SECONDS + 3.0 - 30.0)


def test_duration_covers_audio_notes_and_cards():
    assert plan(audio=100.0).duration == pytest.approx(plan().preroll + 100.0 + 0.5, abs=0.02)
    t = plan(audio=1.0)
    assert t.duration == pytest.approx(50.0 + t.preroll + TAIL_SECONDS, abs=0.02)
    late = plan(audio=1.0, cards=(Card(60.0, 70.0, "left", "a", "b"),))
    assert late.duration >= late.first_note + 70.0
    assert late.frames == round(late.duration * 60)
