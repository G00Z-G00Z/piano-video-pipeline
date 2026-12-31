"""The thumbnail: which moment of the piece it shows and how big its text is.

It depends only on the MIDI and the settings, never on the recording, so the
`render` and `thumbnail` commands draw the same image.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from piano_video.domain.notes import Note
from piano_video.domain.overlay import count_lines
from piano_video.domain.settings import TextStyle

WIDTH, HEIGHT = 1280, 720
# the frame is drawn at the size the default video has, then scaled down
FRAME_WIDTH, FRAME_HEIGHT = 1920, 1080
# a note counts once it is this far into the screen, not when only its tip shows
ENTERED = 0.9
SIDE_MARGIN, EDGE_MARGIN = 80, 24
MAX_TITLE_LINES, MIN_TITLE_SIZE = 3, 24
# thumbnail size over video size (at 1080p): it is read on a phone
TITLE_FACTOR, COMPOSER_FACTOR, PIANIST_FACTOR = 1.5, 1.4, 1.5


@dataclass(frozen=True)
class Cover:
    """The text in front of the notes; sizes and positions in thumbnail pixels."""

    title: str
    composer: str
    pianist: str
    title_size: int
    composer_size: int
    pianist_size: int
    center: int  # vertical center of the text, in the area above the keyboard


def busiest_time(notes: Sequence[Note], fall: float, keys: tuple[int, int], fps: int) -> float:
    """MIDI second, on a frame, with the most notes on screen.

    `fall` is how long a note is shown before it reaches the keyboard. Ties go to
    the moment with more keys down, then to the earliest one.
    """
    # with every note off the keyboard there is nothing better to look at
    shown = [n for n in notes if keys[0] <= n.pitch <= keys[1]] or list(notes)
    onsets = np.sort([n.onset for n in shown])
    ends = np.sort([n.onset + n.duration for n in shown])
    times = np.arange(int(np.floor((onsets[0] - fall) * fps)), int(np.ceil(ends[-1] * fps)) + 1) / fps
    gone = np.searchsorted(ends, times, "right")
    visible = np.searchsorted(onsets, times + ENTERED * fall, "right") - gone
    down = np.searchsorted(onsets, times, "right") - gone
    return float(times[np.argmax(visible * (len(shown) + 1) + down)])


def _fits(cover: Cover, height: float) -> bool:
    width = WIDTH - 2 * SIDE_MARGIN
    try:
        lines = count_lines(cover.title, cover.title_size, width)
    except ValueError:  # a word wider than the image
        return False
    used = lines * cover.title_size + cover.composer_size + (2 * cover.pianist_size if cover.pianist else 0)
    return lines <= MAX_TITLE_LINES and used <= height


def layout_cover(title: str, composer: str, pianist: str, text: TextStyle, keyboard_size: float) -> Cover:
    """The configured sizes, enlarged; a long title shrinks until it fits above the keyboard."""
    area = HEIGHT * (1 - keyboard_size)
    size = round(text.title_size * TITLE_FACTOR)
    while True:
        cover = Cover(
            title, composer, pianist, size,
            round(text.composer_size * COMPOSER_FACTOR), round(text.credit_size * PIANIST_FACTOR),
            round(area / 2),
        )
        if size <= MIN_TITLE_SIZE or _fits(cover, area - 2 * EDGE_MARGIN):
            return cover
        size = max(MIN_TITLE_SIZE, size - 4)
