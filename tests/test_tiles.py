from pathlib import Path

import numpy as np

from piano_video.audio import Note
from piano_video.themes import load_theme
from piano_video.tiles import TilesRenderer, assign_hands, key_layout, split_hands, visual_ends


def test_split_hands_by_pitch():
    assert split_hands([40, 59, 60, 72], split=60) == ["left", "left", "right", "right"]


def test_score_hands_win_over_the_pitch_split():
    notes = [Note(0, 1, 64, 80, "n0"), Note(0, 1, 50, 80, "n1"), Note(0, 1, 72, 80, "n2")]
    assert assign_hands(notes, {"n0": "left", "n1": "right"}) == ["left", "right", "right"]


def test_key_layout_covers_88_keys_across_width():
    keys = key_layout(1920)
    assert len(keys) == 88
    assert sum(1 for k in keys.values() if not k.black) == 52
    assert keys[21].x0 == 0
    assert abs(keys[108].x1 - 1920) < 1
    # C#4 is a black key between C4 and D4
    assert keys[61].black
    assert keys[60].x0 < keys[61].x0 < keys[62].x0


def test_repeated_pitch_leaves_a_gap():
    notes = [Note(1.0, 0.5, 60, 80), Note(1.3, 0.5, 60, 80), Note(1.0, 2.0, 64, 80)]
    ends = visual_ends(notes, gap=0.05)
    assert ends[0] == 1.25
    assert ends[1] == 1.8
    assert ends[2] == 3.0


def test_very_short_notes_stay_visible():
    assert visual_ends([Note(1.0, 0.02, 60, 80)], gap=0.05, minimum=0.12) == [1.12]


THEMES_DIR = Path(__file__).resolve().parent.parent / "themes"
CALM = load_theme("calm", THEMES_DIR)


def make_renderer(theme: str = "calm", **kwargs) -> TilesRenderer:
    kwargs["theme"] = load_theme(theme, THEMES_DIR)
    return TilesRenderer([Note(2.0, 0.5, 60, 80, "n0")], 640, 360, "T", "C", duration=10.0, **kwargs)


def test_key_lights_at_the_frame_nearest_to_the_onset():
    renderer = make_renderer(fps=60)
    assert renderer.pressed(2.0 - 1 / 60) == {}
    assert renderer.pressed(2.0 - 0.4 / 60) == {60: 0}
    assert renderer.pressed(2.0) == {60: 0}
    assert renderer.pressed(2.6) == {}


def test_frame_changes_the_key_color_at_onset():
    renderer = make_renderer(fps=60)
    key = renderer.keys[60]
    x, y = int((key.x0 + key.x1) / 2), 360 - 6
    before, at = renderer.frame(2.0 - 1 / 60), renderer.frame(2.0)
    assert before.shape == (360, 640, 3)
    assert np.abs(before[y, x].astype(int) - at[y, x].astype(int)).sum() > 60


def test_tile_reaches_the_keyboard_at_onset():
    renderer = make_renderer(fps=60)
    key = renderer.keys[60]
    x = int((key.x0 + key.x1) / 2)
    row = renderer.keyboard_top - 30
    empty = renderer.frame(9.0)[row, x].astype(int)
    assert np.abs(renderer.frame(2.0)[row, x].astype(int) - empty).sum() > 100
    # half a second earlier the tile is still above that row
    assert np.abs(renderer.frame(1.5)[row, x].astype(int) - empty).sum() < 40


def test_vivid_theme_varies_color_by_pitch_and_keeps_hands_apart():
    import colorsys


    vivid = load_theme("vivid", THEMES_DIR)
    hue = lambda rgb: colorsys.rgb_to_hsv(*(c / 255 for c in rgb))[0] * 360
    assert vivid.color(60, "right") != vivid.color(84, "right")
    # left hand stays in cool hues, right hand in warm ones
    assert all(130 <= hue(vivid.color(p, "left")) <= 275 for p in range(21, 109))
    assert all(hue(vivid.color(p, "right")) >= 295 or hue(vivid.color(p, "right")) <= 60 for p in range(21, 109))


def test_vivid_key_still_lights_exactly_at_onset():
    renderer = make_renderer(fps=60, theme="vivid")
    key = renderer.keys[60]
    x, y = int((key.x0 + key.x1) / 2), 360 - 6
    before, at = renderer.frame(2.0 - 1 / 60), renderer.frame(2.0)
    assert np.abs(before[y, x].astype(int) - at[y, x].astype(int)).sum() > 60


def test_cards_never_reach_the_played_keys():
    from piano_video.narration import Card

    notes = [Note(2.0, 0.5, 45, 80, "a"), Note(2.0, 0.5, 93, 80, "b")]
    cards = [Card(-2.0, 4.0, "left", "Texto largo de prueba", "A long test text")]
    plain = TilesRenderer(notes, 1920, 1080, "T", "C", duration=10.0, theme=CALM)
    narrated = TilesRenderer(notes, 1920, 1080, "T", "C", duration=10.0, theme=CALM, cards=cards)
    changed = np.argwhere(np.abs(plain.frame(2.5).astype(int) - narrated.frame(2.5)).sum(axis=2) > 0)
    assert len(changed)
    assert changed[:, 1].max() < narrated.keys[45].x0


def test_card_without_room_is_rejected():
    import pytest

    from piano_video.narration import Card

    with pytest.raises(ValueError, match="espacio"):
        TilesRenderer(
            [Note(2.0, 0.5, 22, 80, "a")], 640, 360, "T", "C", theme=CALM,
            cards=[Card(0, 6, "left", "a", "b")],
        )


def key_pixel(renderer, pitch, t):
    """Color near the bottom of a white key."""
    key = renderer.keys[pitch]
    return renderer.frame(t)[renderer.height - 6, int((key.x0 + key.x1) / 2)].astype(int)


def test_vivid_key_keeps_an_afterglow_that_fades_after_release():
    renderer = make_renderer(fps=60, theme="vivid")  # released at 2.5 s
    idle = key_pixel(renderer, 60, 1.0)
    early = np.abs(key_pixel(renderer, 60, 2.55) - idle).sum()
    later = np.abs(key_pixel(renderer, 60, 2.8) - idle).sum()
    assert early > 120
    assert later < early
    assert np.abs(key_pixel(renderer, 60, 3.6) - idle).sum() < 12


def test_vivid_halo_spills_onto_the_neighbouring_key_only_once_struck():
    renderer = make_renderer(fps=60, theme="vivid")
    idle = key_pixel(renderer, 62, 1.0)
    assert np.abs(key_pixel(renderer, 62, 2.0 - 1 / 60) - idle).sum() < 12
    assert np.abs(key_pixel(renderer, 62, 2.0) - idle).sum() > 30


def test_title_card_is_gone_before_the_first_tile_and_narration():
    from piano_video.narration import Card
    from piano_video.render import INTRO_SECONDS, opening_seconds
    from piano_video.tiles import fall_seconds

    fall = fall_seconds(1080, 60)
    assert opening_seconds(fall, []) == INTRO_SECONDS + fall
    first = opening_seconds(fall, [Card(-5, 2, "left", "a", "b")])
    assert first - 5 >= INTRO_SECONDS


def credited(**kwargs) -> TilesRenderer:
    notes = [Note(7.0, 0.5, 45, 80, "a"), Note(7.0, 0.5, 93, 80, "b")]
    return TilesRenderer(
        notes, 1920, 1080, "Arabesque", "Friedrich Burgmüller", theme=CALM, duration=20.0, intro=3.5, **kwargs
    )


def changed_pixels(a, b):
    return np.argwhere(np.abs(a.astype(int) - b).sum(axis=2) > 0)


def test_title_card_names_the_pianist():
    named, unnamed = credited(pianist="Ana Pérez"), credited()
    assert len(changed_pixels(named.frame(1.0), unnamed.frame(1.0)))
    assert unnamed.credit is None


def test_corner_credit_stays_clear_of_played_keys_and_cards():
    named, unnamed = credited(pianist="Ana Pérez"), credited()
    changed = changed_pixels(named.frame(6.0), unnamed.frame(6.0))
    assert len(changed)
    assert changed[:, 1].max() < named.keys[45].x0
    assert changed[:, 0].max() < 1080 * 0.2
