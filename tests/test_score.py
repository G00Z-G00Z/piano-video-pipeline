from piano_video.score import ActiveNotes, add_note_ids


def test_add_note_ids_numbers_every_note():
    xml = "<measure><note><pitch/></note><note/><notations/></measure>"
    out = add_note_ids(xml)
    assert out.count('id="n') == 2
    assert "<notations/>" in out


def test_active_notes_follow_timemap():
    timemap = [
        {"qstamp": 0.0, "on": ["a", "b"]},
        {"qstamp": 1.0, "on": ["c"], "off": ["a"]},
        {"qstamp": 2.0, "off": ["b", "c"]},
    ]
    active = ActiveNotes(timemap)
    assert active.at(-1.0) == frozenset()
    assert active.at(0.0) == {"a", "b"}
    assert active.at(1.5) == {"b", "c"}
    assert active.at(5.0) == frozenset()
    # last note set is kept for the final chord when asked to hold
    assert active.at(5.0, hold_last=True) == {"b", "c"}


def test_repeated_passes_map_back_to_written_ids():
    timemap = [
        {"qstamp": 0.0, "on": ["a"], "measureOn": "m1"},
        {"qstamp": 1.0, "on": ["a-rend2"], "off": ["a"], "measureOn": "m1-rend2"},
    ]
    active = ActiveNotes(timemap)
    assert active.at(1.0) == {"a"}
    assert active.measure_at(1.0) == "m1"


def test_hold_last_only_holds_the_final_chord():
    timemap = [
        {"qstamp": 0.0, "on": ["a"]},
        {"qstamp": 1.0, "off": ["a"]},
        {"qstamp": 2.0, "on": ["b"]},
        {"qstamp": 3.0, "off": ["b"]},
    ]
    active = ActiveNotes(timemap)
    # a mid-piece rest shows nothing, even when holding
    assert active.at(1.5, hold_last=True) == frozenset()
    # past the last entry the final chord stays lit
    assert active.at(5.0, hold_last=True) == {"b"}
