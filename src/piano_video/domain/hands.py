"""Decide which hand played each note and keep repeated keys visible."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from piano_video.domain.notes import LEFT, RIGHT, Note

MIDDLE_C = 60

# Costs of `smart_hands`, in "semitones of hand movement"
CHORD_WINDOW = 0.045  # seconds: onsets this close are struck together
BEAM = 64  # hand states kept after each chord
SPAN = 7  # semitones a hand covers without stretching (a five-finger position)
OCTAVE = 12  # beyond this a hand can barely reach
STRETCH_COST = 2.0  # per semitone beyond SPAN, keys still held included
REACH_COST = 8.0  # extra per semitone beyond OCTAVE
REST = 0.5  # seconds after which moving a hand costs half
REGISTER_COST = 0.05  # per semitone on the far side of middle C
CROSS_COST = 2.0  # per semitone the left hand reaches above the right one
HOME = (48.0, 72.0)  # where the left and right hands start


def assign_channels(notes: Sequence[Note], known: Mapping[int, str]) -> list[Note]:
    """Hand from the score match (`known`: note index -> "left"/"right"), else by pitch."""
    result = []
    for index, note in enumerate(notes):
        hand = known.get(index, "left" if note.pitch < MIDDLE_C else "right")
        result.append(replace(note, channel=LEFT if hand == "left" else RIGHT))
    return result


@dataclass(frozen=True)
class HandSection:
    """A manual correction: from `start` to `end`, keys below `split` are the left hand's."""

    start: float  # seconds of the piece, 0 is the first note
    end: float
    split: int  # MIDI pitch


def override_hands(notes: Sequence[Note], sections: Sequence[HandSection], scale: float = 1.0) -> list[Note]:
    """Apply the corrections to notes that have hands; `scale` turns their onsets into piece seconds."""
    if not notes or not sections:
        return list(notes)
    first = min(n.onset for n in notes)
    result = []
    for note in notes:
        at = (note.onset - first) * scale
        for section in sections:
            if section.start <= at < section.end:
                note = replace(note, channel=LEFT if note.pitch < section.split else RIGHT)
        result.append(note)
    return result


@dataclass(frozen=True)
class _Hand:
    center: float  # where it last played
    time: float = -1e9
    held: tuple[tuple[int, float], ...] = ()  # (pitch, release time) of keys still down


def _play(hand: _Hand, chord: Sequence[Note], side: int, now: float) -> tuple[float, _Hand]:
    """Cost for one hand (`side` 0 is left) of striking `chord`, and the hand afterwards."""
    held = tuple((pitch, end) for pitch, end in hand.held if end > now + CHORD_WINDOW)
    if not chord:
        return 0.0, replace(hand, held=held)
    new = [n.pitch for n in chord]
    every = new + [pitch for pitch, _ in held]
    center = (min(new) + max(new)) / 2
    spread = max(every) - min(every)
    cost = STRETCH_COST * max(0, spread - SPAN) + REACH_COST * max(0, spread - OCTAVE)
    cost += abs(center - hand.center) / (1 + (now - hand.time) / REST)
    cost += REGISTER_COST * sum(max(0, p - MIDDLE_C if side == 0 else MIDDLE_C - p) for p in new)
    held += tuple((n.pitch, n.onset + n.duration) for n in chord)
    return cost, _Hand(center, now, held)


def _chords(notes: Sequence[Note]) -> list[list[int]]:
    """Indices of the notes struck together, in time order, each from low to high."""
    chords: list[list[int]] = []
    for index in sorted(range(len(notes)), key=lambda i: notes[i].onset):
        if chords and notes[index].onset - notes[chords[-1][0]].onset <= CHORD_WINDOW:
            chords[-1].append(index)
        else:
            chords.append([index])
    return [sorted(chord, key=lambda i: notes[i].pitch) for chord in chords]


def smart_hands(notes: Sequence[Note], known: Mapping[int, str] | None = None) -> dict[int, str]:
    """Hand of every note, judged from what was played; the hands in `known` are kept.

    A beam search over the chords: each is cut into a lower (left) and an upper (right)
    part, and the cheapest way for two hands to play them all wins.
    """
    known = known or {}
    # (total cost, left hand, right hand, path as a linked list of (chord, hands))
    beam = [(0.0, _Hand(HOME[0]), _Hand(HOME[1]), None)]
    for chord in _chords(notes):
        now = notes[chord[0]].onset
        options = {
            tuple(known.get(i, "left" if rank < cut else "right") for rank, i in enumerate(chord))
            for cut in range(len(chord) + 1)
        }
        grown = []
        for total, left, right, path in beam:
            for hands in sorted(options):
                low = [notes[i] for i, hand in zip(chord, hands) if hand == "left"]
                high = [notes[i] for i, hand in zip(chord, hands) if hand == "right"]
                left_cost, new_left = _play(left, low, 0, now)
                right_cost, new_right = _play(right, high, 1, now)
                below = [p for p, _ in new_left.held]
                above = [p for p, _ in new_right.held]
                cross = max(0, max(below) - min(above)) if below and above else 0
                cost = total + left_cost + right_cost + CROSS_COST * cross
                grown.append((cost, new_left, new_right, ((chord, hands), path)))
        beam, seen = [], set()
        for state in sorted(grown, key=lambda s: s[0]):
            key = (state[1], state[2])
            if key not in seen:
                seen.add(key)
                beam.append(state)
                if len(beam) == BEAM:
                    break
    result, path = {}, beam[0][3]
    while path:
        (chord, hands), path = path
        result.update(zip(chord, hands))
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
