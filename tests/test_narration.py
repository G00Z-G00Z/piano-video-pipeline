import pytest

from piano_video.domain.narration import Card, parse_cards
from piano_video.domain.settings import ConfigError


def card(start=0, end=6, side="left", es="Hola", en="Hi") -> dict:
    return {"start": start, "end": end, "side": side, "es": es, "en": en}


def test_cards_are_returned_in_time_order():
    cards = parse_cards([card(10, 16), card(-3, 6, "right")])
    assert [c.start for c in cards] == [-3, 10]
    assert cards[1] == Card(10, 16, "left", "Hola", "Hi")


@pytest.mark.parametrize(
    "entries, message",
    [
        ([card(5, 5)], "end"),
        ([card(side="top")], "side"),
        ([card(es=" ")], "es"),
        ([card(end=3, es="x" * 60)], "rápido"),
        ([card(0, 8), card(7, 14)], "encima"),
        ([{k: v for k, v in card().items() if k != "en"}], "en"),
        (None, "card"),
        ([{**card(), "color": "red"}], "color"),
    ],
)
def test_invalid_cards_are_rejected(entries, message):
    with pytest.raises(ConfigError, match=message):
        parse_cards(entries)
