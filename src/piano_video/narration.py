"""Narration cards shown beside the falling notes (pieces/<piece>/narration.toml)."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from piano_video.config import ConfigError, _read

SIDES = ("left", "right")
FADE = 0.6  # seconds to fade in and to fade out
MAX_CHARS_PER_SECOND = 15
CARD_WIDTH, MIN_CARD_WIDTH, CARD_MARGIN = 460, 250, 32  # pixels at 1080p


@dataclass(frozen=True)
class Card:
    start: float  # seconds of the piece: 0 is the first note
    end: float
    side: str
    es: str
    en: str


def load_narration(path: Path) -> tuple[Card, ...]:
    """Read and validate the cards; no file means no narration."""
    if not path.exists():
        return ()
    entries = _read(path).get("card")
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise ConfigError(f"{path}: se esperan tarjetas [[card]]")
    cards = sorted((_card(path, i, e) for i, e in enumerate(entries, 1)), key=lambda c: c.start)
    for before, after in zip(cards, cards[1:]):
        if after.start < before.end:
            raise ConfigError(f"{path}: la tarjeta de {after.start} s se encima con la anterior")
    return tuple(cards)


def _card(path: Path, number: int, entry: dict) -> Card:
    def fail(message: str):
        raise ConfigError(f"{path}, tarjeta {number}: {message}")

    for key in ("start", "end"):
        if type(entry.get(key)) not in (int, float):
            fail(f"{key} debe ser un número (segundos de la pieza)")
    if entry.get("side") not in SIDES:
        fail(f"side debe ser uno de {SIDES}")
    for key in ("es", "en"):
        if not isinstance(entry.get(key), str) or not entry[key].strip():
            fail(f"{key} debe ser un texto no vacío")
    card = Card(entry["start"], entry["end"], entry["side"], entry["es"].strip(), entry["en"].strip())
    if card.end - card.start <= 2 * FADE:
        fail(f"end debe ser al menos {2 * FADE} s después de start")
    readable = card.end - card.start - FADE
    for key, value in (("es", card.es), ("en", card.en)):
        if len(value) / readable > MAX_CHARS_PER_SECOND:
            fail(
                f"{key} es demasiado rápido de leer ({len(value) / readable:.0f} caracteres/s, "
                f"máximo {MAX_CHARS_PER_SECOND})"
            )
    return card


def opacity(card: Card, t: float) -> float:
    """0 to 1 with a smooth fade at both ends; `t` in seconds of the piece."""
    amount = min(max(min(t - card.start, card.end - t) / FADE, 0.0), 1.0)
    return amount * amount * (3 - 2 * amount)


def free_widths(pitches: Sequence[int], width: int) -> tuple[float, float]:
    """Width to the left and to the right of every key the piece plays."""
    from piano_video.tiles import key_layout

    keys = key_layout(width)
    return keys[min(pitches)].x0, width - keys[max(pitches)].x1


def wrap(text: str, measure: Callable[[str], float], width: float) -> list[str]:
    lines: list[str] = []
    for word in text.split():
        candidate = f"{lines[-1]} {word}" if lines else word
        if lines and measure(candidate) <= width:
            lines[-1] = candidate
        else:
            lines.append(word)
    return lines


def card_image(card: Card, width: int, unit: float, accents, ornament: bool = False):
    """Dark translucent panel: Spanish text, smaller English below, color bar on top.
    With `ornament` it is lapis with ivory text, a double gold frame and a star on top."""
    from PIL import Image, ImageDraw

    from piano_video.text import font, serif_font

    def px(value: float) -> int:
        return max(1, round(value * unit))

    pad, gap = px(26), px(16)
    spanish, english = (250, 248, 255, 255), (182, 188, 222, 255)
    if ornament:
        spanish, english = (248, 241, 220, 255), (216, 196, 143, 255)
    inner = width - 2 * pad
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    blocks = []
    for text, face, line_height, color in (
        (card.es, serif_font(px(40)), px(48), spanish),
        (card.en, font(px(22)), px(31), english),
    ):
        lines = wrap(text, lambda s: probe.textlength(s, font=face), inner)
        if any(probe.textlength(line, font=face) > inner for line in lines):
            raise ValueError(f"no hay espacio para el texto de la tarjeta: {text!r}")
        blocks.append((lines, face, line_height, color))

    height = 2 * pad + gap + sum(len(lines) * line_height for lines, _, line_height, _ in blocks)
    if ornament:
        image, draw, y = _ornate_panel(width, height, px, accents)
        _draw_blocks(draw, blocks, pad, y + pad + px(8), gap)
        return image
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (0, 0, width - 1, height - 1), radius=px(18),
        fill=(10, 8, 26, 205), outline=(255, 255, 255, 45), width=px(1.5),
    )
    bar = px(5)
    ramp = Image.new("RGBA", (2, 1))
    ramp.putdata([(*accents[0], 255), (*accents[1], 255)])
    image.paste(ramp.resize((inner, bar), Image.BILINEAR), (pad, px(12)))
    _draw_blocks(draw, blocks, pad, pad + px(4), gap)
    return image


def _draw_blocks(draw, blocks, x: int, y: int, gap: int) -> None:
    for lines, face, line_height, color in blocks:
        for line in lines:
            draw.text((x, y), line, font=face, fill=color)
            y += line_height
        y += gap


def _ornate_panel(width: int, height: int, px, accents):
    """Empty framed panel; returns the image, its draw and the frame's top row."""
    from PIL import Image, ImageDraw

    from piano_video.text import star_points

    gold, lapis = (217, 173, 82), (6, 19, 56)
    top, inset, pad = px(18), px(8), px(26)  # `top` is room for the star above the frame
    image = Image.new("RGBA", (width, height + top), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (0, top, width - 1, top + height - 1), radius=px(18),
        fill=(*lapis, 230), outline=(*gold, 224), width=px(2),
    )
    draw.rounded_rectangle(
        (inset, top + inset, width - 1 - inset, top + height - 1 - inset), radius=px(12),
        outline=(*gold, 112), width=px(1),
    )
    ramp = Image.new("RGBA", (2, 1))
    ramp.putdata([(*accents[0], 255), (*accents[1], 255)])
    image.paste(ramp.resize((width - 2 * pad, px(2)), Image.BILINEAR), (pad, top + px(16)))
    draw.polygon(
        star_points(width / 2, top, px(17), 8, 0.6), fill=(*lapis, 255), outline=(*gold, 255), width=px(2)
    )
    draw.polygon(star_points(width / 2, top, px(7), 4, 0.4), fill=(*gold, 255))
    return image, draw, top
