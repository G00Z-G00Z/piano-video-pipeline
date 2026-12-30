"""Narration cards shown beside the falling notes (pieces/<piece>/narration.toml)."""

from dataclasses import dataclass

from piano_video.domain.errors import ConfigError

SIDES = ("left", "right")
KEYS = ("start", "end", "side", "es", "en")
FADE = 0.6  # seconds to fade in and to fade out
MAX_CHARS_PER_SECOND = 15


@dataclass(frozen=True)
class Card:
    start: float  # seconds of the piece: 0 is the first note
    end: float
    side: str
    es: str
    en: str


def parse_cards(entries: object) -> tuple[Card, ...]:
    """Validate the [[card]] tables and return them in time order."""
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise ConfigError("se esperan tarjetas [[card]]")
    cards = sorted((_card(i, e) for i, e in enumerate(entries, 1)), key=lambda c: c.start)
    for before, after in zip(cards, cards[1:]):
        if after.start < before.end:
            raise ConfigError(f"la tarjeta de {after.start} s se encima con la anterior")
    return tuple(cards)


def _card(number: int, entry: dict) -> Card:
    def fail(message: str):
        raise ConfigError(f"tarjeta {number}: {message}")

    for key in entry:
        if key not in KEYS:
            fail(f"clave desconocida {key}")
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
