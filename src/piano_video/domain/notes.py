"""What was played."""

from dataclasses import dataclass

# MIDI channel that carries each hand to the note renderer
RIGHT, LEFT = 0, 1


@dataclass(frozen=True)
class Note:
    onset: float  # seconds
    duration: float
    pitch: int
    velocity: int
    channel: int = RIGHT


@dataclass(frozen=True)
class Pedal:
    time: float  # seconds
    value: int  # sustain pedal, 0 to 127
