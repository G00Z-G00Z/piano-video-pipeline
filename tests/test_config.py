from pathlib import Path

import pytest

from piano_video.adapters.toml_config import load_piece
from piano_video.domain.settings import ConfigError

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = ROOT / "config" / "pipeline.toml"


def make_piece(directory: Path, extra: str = "", piece: str = "") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    text = f'[piece]\ntitle = "T"\ncomposer = "C"\nmidi = "a.mid"\n{piece}'
    (directory / "piece.toml").write_text(text + extra, encoding="utf-8")
    return directory


def test_example_piece_loads():
    piece = load_piece(ROOT / "pieces" / "arabesque", DEFAULTS)
    assert piece.style.background.name == "calm.png" and piece.style.background.is_file()
    assert (piece.style.left, piece.style.right) == ("#2cf2dc", "#ffbf2e")
    assert piece.score.name == "score.musicxml"
    assert 4 <= len(piece.cards) <= 6


def test_the_factory_settings_name_no_pianist(tmp_path):
    assert load_piece(make_piece(tmp_path), DEFAULTS).pianist == ""


def test_piece_overrides_defaults(tmp_path):
    piece = load_piece(make_piece(tmp_path, '[video]\nfps = 30\n[style.hands]\nleft = "#000000"\n'), DEFAULTS)
    assert piece.video.fps == 30 and piece.video.width == 1920
    assert piece.style.left == "#000000" and piece.style.right == "#ffbf2e"


def test_the_hand_split_is_auto_and_a_piece_can_override_it(tmp_path):
    assert load_piece(make_piece(tmp_path), DEFAULTS).style.split == "auto"
    directory = make_piece(tmp_path, '[style.hands]\nsplit = "off"\n')
    assert load_piece(directory, DEFAULTS).style.split == "off"


def test_background_is_relative_to_the_file_that_declares_it(tmp_path):
    (tmp_path / "bg.png").write_bytes(b"")
    piece = load_piece(make_piece(tmp_path, '[style]\nbackground = "bg.png"\n'), DEFAULTS)
    assert piece.style.background == tmp_path / "bg.png"


@pytest.mark.parametrize(
    "extra, message",
    [
        ('[style]\nbackground = "nope.png"\n', "nope.png"),
        ("[video]\nfpss = 3\n", "video.fpss"),
        ('[video]\nmode = "score"\n', "video.mode"),
        ("[video]\nfps = 0\n", "video.fps"),
        ("[video]\nwidth = 1919\n", "video.width"),
        ("[nada]\nx = 1\n", "nada"),
        ('[style]\ntheme = "calm"\n', "style.theme"),
        ('[publish]\nprivacy = "private"\n', "publish"),
        ('[text]\nlanguage = "es"\n', "text"),
        ('[style.hands]\nleft = "red"\n', "style.hands.left"),
        ('[style.hands]\nsplit = "score"\n', "style.hands.split"),
        ("[style.card]\nbox_opacity = 2\n", "box_opacity"),
        ('[style.text]\nfont = "a,b"\n', "style.text.font"),
        ('[channel]\npianist = "a\\nb"\n', "channel.pianist"),
        ('[audio]\nsource = "file"\n', "audio.file"),
        ('[audio]\nsource = "file"\nfile = "a.mp3"\nscale = 1.1\n', "audio.scale"),
        ("[style.visualizer]\npreroll = 2\n", "preroll"),
        ('[style.visualizer]\nbg-img-path = "x"\n', "bg-img-path"),
        ("[style.visualizer]\nscroll-speed = 2\n", "scroll-speed"),
        ('[style.visualizer]\nquality = "HIGH\\npreroll 9"\n', "quality"),
        ('[style.visualizer]\n"a b" = 1\n', "a b"),
        ("[style.visualizer]\nparticles-count = {a = 1}\n", "particles-count"),
        ("[style.visualizer]\ntime-scale = 0\n", "time-scale"),
        ("[style.visualizer]\nkeyboard-size = 0.9\n", "keyboard-size"),
        ('[style.visualizer]\nmin-key = "C1"\n', "min-key"),
    ],
)
def test_invalid_settings_are_rejected(tmp_path, extra, message):
    with pytest.raises(ConfigError, match=message):
        load_piece(make_piece(tmp_path, extra), DEFAULTS)


def test_a_misspelled_score_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="scor.musicxml"):
        load_piece(make_piece(tmp_path, piece='score = "scor.musicxml"\n'), DEFAULTS)


def test_command_line_audio_drops_the_offset_of_another_recording(tmp_path):
    directory = make_piece(tmp_path, '[audio]\nsource = "file"\nfile = "a.mp3"\noffset = 1.0\nscale = 1.1\n')
    piece = load_piece(directory, DEFAULTS, overrides={"audio": {"source": "file", "file": "/x/b.wav"}})
    assert piece.audio.file == Path("/x/b.wav") and piece.audio.offset is None
    assert piece.audio.scale is None
