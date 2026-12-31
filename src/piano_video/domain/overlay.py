"""Where the text goes: title card, pianist credit and narration cards.

Positions are in video pixels and times in video seconds. Nothing is measured
with a font here: text size is estimated, and the subtitle engine wraps it.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from piano_video.domain.narration import Card
from piano_video.domain.notes import Note
from piano_video.domain.settings import CardStyle, TextStyle, VideoFormat
from piano_video.domain.timeline import INTRO_SECONDS

BLACK_PITCH_CLASSES = {1, 3, 6, 8, 10}
# at 1080p
CARD_MARGIN, CARD_PADDING, MIN_CARD_WIDTH, CARD_TOP = 32, 18, 250, 184
CREDIT_TOP = 36
CHAR_WIDTH = 0.45  # average character, as a fraction of the font size
LINE_HEIGHT = 1.0  # libass makes a line about as high as the font size


@dataclass(frozen=True)
class TitleCard:
    start: float
    end: float
    title: str
    composer: str
    pianist: str


@dataclass(frozen=True)
class Credit:
    start: float
    end: float
    side: str  # top corner, "left" or "right"
    text: str


@dataclass(frozen=True)
class CardBox:
    start: float
    end: float
    x: int  # left edge of the box
    width: int
    y: int  # top edge
    bottom: int  # estimated bottom edge
    es: str
    en: str


@dataclass(frozen=True)
class Overlay:
    title: TitleCard
    credit: Credit | None
    cards: tuple[CardBox, ...]


def _white_keys_below(pitch: int) -> int:
    return sum(1 for p in range(pitch) if p % 12 not in BLACK_PITCH_CLASSES)


def key_edges(pitch: int, width: int, keys: tuple[int, int]) -> tuple[float, float]:
    """Horizontal edges of a key when the keyboard shows the `keys` range."""
    low, high = keys
    low -= low % 12 in BLACK_PITCH_CLASSES
    high += high % 12 in BLACK_PITCH_CLASSES
    first = _white_keys_below(low)
    white = width / (_white_keys_below(high + 1) - first)
    x = (_white_keys_below(pitch) - first) * white
    if pitch % 12 in BLACK_PITCH_CLASSES:
        return x - white / 2, x + white / 2
    return x, x + white


def free_widths(pitches: Sequence[int], width: int, keys: tuple[int, int]) -> tuple[float, float]:
    """Width to the left and to the right of every key the piece plays."""
    shown = [p for p in pitches if keys[0] <= p <= keys[1]]
    if not shown:
        return float(width), float(width)
    return key_edges(min(shown), width, keys)[0], width - key_edges(max(shown), width, keys)[1]


def count_lines(text: str, size: float, width: float) -> int:
    """Estimated number of lines after word wrapping."""
    per_line = max(1, int(width / (size * CHAR_WIDTH)))
    lines, used = 1, -1
    for word in text.split():
        if len(word) > per_line:
            raise ValueError(f"la palabra {word!r} no cabe a lo ancho de la tarjeta")
        if used + 1 + len(word) > per_line:
            lines, used = lines + 1, len(word)
        else:
            used += 1 + len(word)
    return lines


def build_overlay(
    notes: Sequence[Note],
    video: VideoFormat,
    text: TextStyle,
    card_style: CardStyle,
    title: str,
    composer: str,
    pianist: str,
    cards: Sequence[Card],
    first_note: float,
    duration: float,
    keyboard_size: float,
    keys: tuple[int, int],
) -> Overlay:
    unit = video.height / 1080
    free = dict(zip(("left", "right"), free_widths([n.pitch for n in notes], video.width, keys)))
    margin, padding, top = (round(v * unit) for v in (CARD_MARGIN, CARD_PADDING, CARD_TOP))
    keyboard_top = video.height * (1 - keyboard_size)
    boxes = []
    for card in cards:
        width = int(min(card_style.width * unit, free[card.side] - 2 * margin))
        if width < MIN_CARD_WIDTH * unit:
            raise ValueError(f"no hay espacio para tarjetas en el lado {card.side!r}: usa el otro lado")
        inner = width - 2 * padding
        try:
            es_lines = count_lines(card.es, card_style.es_size * unit, inner)
            en_lines = count_lines(card.en, card_style.en_size * unit, inner)
        except ValueError as error:
            raise ValueError(
                f"la tarjeta de {card.start} s: {error}; parte la palabra, sube style.card.width "
                "o baja style.card.es_size y en_size"
            ) from None
        height = 2 * padding + round(
            unit * LINE_HEIGHT * (
                es_lines * card_style.es_size + card_style.en_size * 0.6 + en_lines * card_style.en_size
            )
        )
        if top + height > keyboard_top - margin:
            raise ValueError(
                f"la tarjeta de {card.start} s es demasiado alta para el espacio sobre el teclado: "
                "acorta el texto o reparte en dos tarjetas, sube style.card.width "
                "o baja style.card.es_size y en_size"
            )
        x = margin if card.side == "left" else video.width - margin - width
        boxes.append(
            CardBox(first_note + card.start, first_note + card.end, x, width, top, top + height, card.es, card.en)
        )
    credit = None
    if pianist:
        line = f"Piano: {pianist}"
        needed = len(line) * text.credit_size * unit * CHAR_WIDTH + 2 * margin
        side = next((s for s in ("right", "left") if free[s] >= needed), None)
        if side:
            credit = Credit(INTRO_SECONDS, duration, side, line)
    return Overlay(TitleCard(0.0, INTRO_SECONDS, title, composer, pianist), credit, tuple(boxes))
