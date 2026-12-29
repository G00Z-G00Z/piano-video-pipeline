import numpy as np

from piano_video.audio import Note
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


def make_renderer(**kwargs) -> TilesRenderer:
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
