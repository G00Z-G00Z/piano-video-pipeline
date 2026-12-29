from piano_video.tiles import key_layout, split_hands


def test_split_hands_by_pitch():
    assert split_hands([40, 59, 60, 72], split=60) == ["left", "left", "right", "right"]


def test_key_layout_covers_88_keys_across_width():
    keys = key_layout(1920)
    assert len(keys) == 88
    assert sum(1 for k in keys.values() if not k.black) == 52
    assert keys[21].x0 == 0
    assert abs(keys[108].x1 - 1920) < 1
    # C#4 is a black key between C4 and D4
    assert keys[61].black
    assert keys[60].x0 < keys[61].x0 < keys[62].x0
