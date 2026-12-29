import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from piano_video.audio import Note
from piano_video.cli import main
from piano_video.config import ConfigError, load_piece, missing_files
from piano_video.themes import load_theme, theme_names
from piano_video.tiles import TilesRenderer

ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT / "themes"
DEFAULTS = ROOT / "config" / "pipeline.toml"


def make_piece(tmp_path: Path, style: str = "") -> Path:
    (tmp_path / "piece.toml").write_text(
        '[piece]\ntitle = "T"\ncomposer = "C"\nmidi = "a.mid"\n[video]\nmode = "tiles"\n' + style,
        encoding="utf-8",
    )
    return tmp_path


def make_renderer(theme, **kwargs) -> TilesRenderer:
    return TilesRenderer([Note(2.0, 0.5, 60, 80)], 640, 360, "T", "C", theme=theme, **kwargs)


def channel(tmp_path: Path, extra: str) -> Path:
    """A copy of the channel config and themes with `extra` appended to pipeline.toml."""
    shutil.copytree(ROOT / "config", tmp_path / "channel" / "config")
    shutil.copytree(THEMES_DIR, tmp_path / "channel" / "themes")
    path = tmp_path / "channel" / "config" / "pipeline.toml"
    path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")
    return path


@pytest.mark.parametrize("name", theme_names(THEMES_DIR))
def test_every_theme_renders(name):
    assert make_renderer(load_theme(name, THEMES_DIR)).frame(2.0).shape == (360, 640, 3)


def test_theme_then_channel_then_piece_then_command_line(tmp_path):
    defaults = channel(tmp_path, '\n[style.effects]\nsparks = 3\nglow = 0.1\n[style.background]\ntop = "#010101"\n')
    piece = make_piece(tmp_path, "[style.effects]\nsparks = 5\nglow_size = 20\n")
    loaded = load_piece(piece, defaults, {"style": {"effects": {"glow_size": 30}}})
    assert loaded.theme.spark_life == 0.5  # theme
    assert loaded.theme.glow == 0.1  # channel over theme
    assert loaded.theme.sparks == 5  # piece over channel
    assert loaded.theme.glow_size == 30  # command line over piece
    assert loaded.theme.background[0] == (1, 1, 1)
    assert loaded.settings["style"]["effects"]["sparks"] == 5


def test_channel_style_also_applies_to_a_piece_with_another_theme(tmp_path):
    defaults = channel(tmp_path, '\n[style.hands.right]\ncolors = ["#010203"]\n')
    theme = load_piece(make_piece(tmp_path, '[style]\ntheme = "vivid"\n'), defaults).theme
    assert theme.color(80, "right") == theme.hands["right"].accent == (1, 2, 3)


def test_hand_colors_accept_a_gradient(tmp_path):
    style = '[style.hands.left]\ncolors = ["#000000", "#c86400"]\nrange = [40, 60]\n'
    theme = load_piece(make_piece(tmp_path, style), DEFAULTS).theme
    assert theme.color(50, "left") == (100, 50, 0)


@pytest.mark.parametrize("line", ["rainbow", "off", "#ff0000"])
def test_line_above_the_keyboard(tmp_path, line):
    theme = load_piece(make_piece(tmp_path, f'[style]\nhit_line = "{line}"\n'), DEFAULTS).theme
    renderer = make_renderer(theme, duration=10.0)
    row = renderer.frame(9.0)[renderer.keyboard_top - 1].astype(int)
    if line == "#ff0000":
        assert np.abs(row - (255, 0, 0)).max() <= 2
    else:
        assert (len(np.unique(row, axis=0)) > 30) == (line == "rainbow")


def test_arabesque_has_its_own_look_and_its_decoration_moves():
    theme = load_piece(ROOT / "pieces" / "arabesque", DEFAULTS).theme
    assert theme.decoration == "arabesque"
    assert theme.color(76, "right") != theme.color(57, "left")
    renderer = make_renderer(theme, duration=30.0, fps=60)
    assert np.abs(renderer.frame(9.0).astype(int) - renderer.frame(12.0)).sum() > 1000
    key = renderer.keys[60]
    x, y = int((key.x0 + key.x1) / 2), 360 - 6
    before, at = renderer.frame(2.0 - 1 / 60), renderer.frame(2.0)
    assert np.abs(before[y, x].astype(int) - at[y, x].astype(int)).sum() > 60


def test_decoration_strength_tunes_how_visible_the_ornament_is(tmp_path):
    def frame(strength):
        style = f'[style]\ndecoration = "arabesque"\ndecoration_strength = {strength}\n'
        theme = load_piece(make_piece(tmp_path, style), DEFAULTS).theme
        return make_renderer(theme, duration=30.0).frame(9.0).astype(int)

    hidden = frame(0)
    faint, full = (np.abs(frame(s) - hidden).sum() for s in (0.5, 1))
    assert 0 < faint < full


def test_decoration_strength_defaults_by_decoration(tmp_path):
    for decoration, strength in (("arabesque", 0.5), ("night", 1.0)):
        piece = make_piece(tmp_path, f'[style]\ndecoration = "{decoration}"\n')
        assert load_piece(piece, DEFAULTS).theme.decoration_strength == strength


IMAGE_STYLE = '[style.background]\nimage = "bg.png"\ndim = 0.5\n'


def test_image_background_is_cropped_and_dimmed(tmp_path):
    Image.new("RGB", (100, 100), (200, 100, 50)).save(tmp_path / "bg.png")
    theme = load_piece(make_piece(tmp_path, IMAGE_STYLE), DEFAULTS).theme
    frame = make_renderer(theme, duration=10.0).frame(9.0)
    assert np.abs(frame[150, 5].astype(int) - (100, 50, 25)).max() <= 2


def test_missing_background_image_is_reported(tmp_path):
    piece = load_piece(make_piece(tmp_path, IMAGE_STYLE), DEFAULTS)
    assert tmp_path / "bg.png" in missing_files(piece)


@pytest.mark.parametrize(
    "style, message",
    [
        ('[style]\ntheme = "../calm"\n', "style.theme"),
        ('[style.hands.right]\ncolors = ["red"]\n', "style.hands.right.colors"),
        ('[style.hands.right]\ncolors = ["#000000", "#ffffff"]\n', "style.hands.right.range"),
        ('[style.hands.right]\ncolors = ["#000000"]\nhue = [1, 2]\n', "colors o hue"),
        ('[style]\ndecoration = "lava"\n', "style.decoration"),
        ('[style]\ndecoration_strength = 2\n', "style.decoration_strength"),
        ('[style]\nhit_line = "blue"\n', "style.hit_line"),
        ('[style.background]\ntop = "#12"\n', "style.background.top"),
        ('[style.background]\nimage = "../x.png"\n', "style.background.image"),
        ("[style.effects]\nglow = 3\n", "style.effects.glow"),
        ("[style.effects]\nsparkle = true\n", "style.effects.sparkle no existe"),
        ("[style.title]\nfont = 1\n", "style.title no existe"),
    ],
)
def test_bad_style_is_an_error_in_validate(tmp_path, capsys, style, message):
    with pytest.raises(ConfigError, match=message):
        load_piece(make_piece(tmp_path, style), DEFAULTS)
    assert main(["--config", str(DEFAULTS), "validate", str(tmp_path)]) == 1
    assert message.split()[0] in capsys.readouterr().err


def test_preview_writes_one_png(tmp_path, capsys):
    from piano_video import render

    piece = make_piece(tmp_path, '[audio]\nsource = "file"\nfile = "a.wav"\noffset = 0.0\n')
    (tmp_path / "a.mid").write_bytes(b"")
    (tmp_path / "a.wav").write_bytes(b"")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(render, "read_notes", lambda _: [Note(1.0, 0.5, 60, 80, "n0")])
        patch.setattr(render, "decode", lambda _, wav: _silence(wav))
        args = ["--config", str(DEFAULTS), "preview", str(piece), "--output", str(tmp_path / "out")]
        assert main([*args, "--at", "3.5"]) == 0
        assert main([*args, "--at", "999"]) == 1
    with Image.open(tmp_path / "out" / "preview.png") as picture:
        assert picture.size == (1920, 1080)
    assert not list((tmp_path / "out").glob("*.mp4"))
    assert "--at" in capsys.readouterr().err


def _silence(path: Path) -> None:
    import wave

    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(8000)
        handle.writeframes(bytes(16000))
