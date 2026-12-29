from pathlib import Path

import pytest

from piano_video.config import ConfigError, load_piece
from piano_video.narration import Card, free_widths, load_narration, opacity, wrap

ROOT = Path(__file__).resolve().parent.parent


def write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "narration.toml"
    path.write_text(body, encoding="utf-8")
    return path


def card(start=0, end=6, side="left", es="Hola", en="Hi") -> str:
    return f'[[card]]\nstart = {start}\nend = {end}\nside = "{side}"\nes = "{es}"\nen = "{en}"\n'


def test_missing_file_means_no_narration(tmp_path):
    assert load_narration(tmp_path / "narration.toml") == ()


def test_cards_are_loaded_in_time_order(tmp_path):
    cards = load_narration(write(tmp_path, card(10, 16) + card(-3, 6, "right")))
    assert [c.start for c in cards] == [-3, 10]
    assert cards[1] == Card(10, 16, "left", "Hola", "Hi")


@pytest.mark.parametrize(
    "body, message",
    [
        (card(5, 5), "end"),
        (card(side="top"), "side"),
        (card(es=" "), "es"),
        (card(end=3, es="x" * 60), "rápido"),
        (card(0, 8) + card(7, 14), "encima"),
        ('[[card]]\nstart = 0\nend = 6\nside = "left"\nes = "a"\n', "en"),
        ("title = 1\n", "card"),
    ],
)
def test_invalid_cards_are_rejected(tmp_path, body, message):
    with pytest.raises(ConfigError, match=message):
        load_narration(write(tmp_path, body))


def test_piece_loads_its_narration():
    piece = load_piece(ROOT / "pieces" / "arabesque", ROOT / "config" / "pipeline.toml")
    assert 4 <= len(piece.narration) <= 6
    assert piece.settings["style"]["decoration"] == "arabesque"


def test_unknown_theme_is_rejected():
    with pytest.raises(ConfigError, match="style.theme"):
        load_piece(
            ROOT / "pieces" / "arabesque", ROOT / "config" / "pipeline.toml",
            {"style": {"theme": "neon"}},
        )


def test_opacity_fades_in_and_out():
    c = Card(1, 7, "left", "a", "b")
    assert opacity(c, 0.9) == 0
    assert 0 < opacity(c, 1.2) < 1
    assert opacity(c, 4) == 1
    assert 0 < opacity(c, 6.8) < 1
    assert opacity(c, 7.1) == 0


def test_free_width_on_each_side_of_the_played_range():
    left, right = free_widths([45, 93], 1920)
    assert 500 < left < 530
    assert 320 < right < 340


def test_wrap_fits_the_width():
    lines = wrap("uno dos tres cuatro", lambda s: len(s), 8)
    assert lines == ["uno dos", "tres", "cuatro"]
