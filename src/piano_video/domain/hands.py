"""Decide which hand played each note and keep repeated keys visible."""

from collections.abc import Mapping, Sequence
from dataclasses import replace

from piano_video.domain.notes import LEFT, RIGHT, Note

MIDDLE_C = 60


def assign_channels(notes: Sequence[Note], known: Mapping[int, str]) -> list[Note]:
    """Hand from the score match (`known`: note index -> "left"/"right"), else by pitch."""
    result = []
    for index, note in enumerate(notes):
        hand = known.get(index, "left" if note.pitch < MIDDLE_C else "right")
        result.append(replace(note, channel=LEFT if hand == "left" else RIGHT))
    return result


def single_hand(notes: Sequence[Note]) -> list[Note]:
    """No split: every note takes the right hand's channel, hence its color."""
    return [replace(note, channel=RIGHT) for note in notes]


def release_before_restrike(notes: Sequence[Note], gap: float = 0.03) -> list[Note]:
    """Release a key `gap` seconds before it is struck again, so both strikes show."""
    result = list(notes)
    following: dict[int, float] = {}
    for index in sorted(range(len(notes)), key=lambda i: notes[i].onset, reverse=True):
        note = notes[index]
        if note.pitch in following:
            room = following[note.pitch] - note.onset
            limit = max(room - gap, room / 2)
            if limit > 0:
                result[index] = replace(note, duration=min(note.duration, limit))
        following[note.pitch] = note.onset
    return result
