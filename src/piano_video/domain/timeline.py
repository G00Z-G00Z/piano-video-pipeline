"""Place the notes, the audio and the text on the video's clock.

Three clocks: MIDI seconds (already scaled to the recording's speed), audio
seconds = MIDI + offset, and video seconds = MIDI + preroll.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from piano_video.domain.narration import Card

INTRO_SECONDS = 3.5  # opening title card, gone before the first note is on screen
TAIL_SECONDS = 2.0
AUDIO_TAIL_SECONDS = 0.5


@dataclass(frozen=True)
class Timeline:
    preroll: float  # video time of MIDI second 0
    audio_delay: float  # video time of audio second 0; negative trims the recording
    first_note: float  # video time of the first note, the 0 of narration.toml
    duration: float
    frames: int


def fall_seconds(keyboard_size: float, time_scale: float) -> float:
    """How long MIDIVisualizer shows a note before it reaches the keyboard.

    Its screen is 2 units high, the keyboard takes `2 * keyboard_size` of them
    and notes fall `time_scale` units per second.
    """
    return 2 * (1 - keyboard_size) / time_scale


def intro_warning(cards: Sequence[Card], fall: float) -> str | None:
    """A card that starts earlier than the first note takes to fall delays the whole video."""
    start = min((card.start for card in cards), default=0.0)
    if -start <= fall:
        return None
    return (
        f"la tarjeta de {start:g} s empieza antes de que caiga la primera nota: "
        f"la introducción se alarga {-start - fall:.1f} s"
    )


def _frames(seconds: float, fps: int) -> int:
    return math.ceil(round(seconds * fps, 6))


def plan_timeline(
    first_onset: float,
    last_end: float,
    offset: float,
    audio_length: float,
    cards: Sequence[Card],
    fall: float,
    fps: int,
) -> Timeline:
    # the first note needs the title gone and room to fall; a card that starts
    # before it must not overlap the title either
    before_first = max([0.0, *(-card.start for card in cards)])
    preroll = _frames(INTRO_SECONDS + max(fall, before_first) - first_onset, fps) / fps
    first_note = preroll + first_onset
    audio_delay = preroll - offset
    ends = [audio_delay + audio_length + AUDIO_TAIL_SECONDS, preroll + last_end + TAIL_SECONDS]
    ends += [first_note + card.end for card in cards]
    frames = _frames(max(ends), fps)
    return Timeline(preroll, audio_delay, first_note, frames / fps, frames)
