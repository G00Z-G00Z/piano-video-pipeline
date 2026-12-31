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


def test_hand_sections_are_read_in_order(tmp_path):
    table = "[[style.hands.section]]\nstart = {}\nend = {}\nsplit = 55\n"
    directory = make_piece(tmp_path, table.format(4, 6) + table.format(1.5, 4))
    sections = load_piece(directory, DEFAULTS).style.sections
    assert [(s.start, s.end, s.split) for s in sections] == [(1.5, 4.0, 55), (4.0, 6.0, 55)]


@pytest.mark.parametrize(
    "tables, message",
    [
        ("start = 0\nend = 2\nsplit = 60\nhand = 1\n", "section.hand"),
        ("start = 0\nend = 2\n", "falta split"),
        ('start = "0"\nend = 2\nsplit = 60\n', "start debe ser un número"),
        ("start = 2\nend = 2\nsplit = 60\n", "end debe ser mayor"),
        ("start = 0\nend = 2\nsplit = 60.5\n", "nota MIDI"),
        ("start = 0\nend = 2\nsplit = 60\n[[style.hands.section]]\nstart = 1\nend = 3\nsplit = 60\n", "traslapan"),
    ],
)
def test_bad_hand_sections_are_rejected(tmp_path, tables, message):
    with pytest.raises(ConfigError, match=message):
        load_piece(make_piece(tmp_path, "[[style.hands.section]]\n" + tables), DEFAULTS)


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


def test_frames_go_through_a_pipe_by_default_and_render_is_configurable(tmp_path):
    render = load_piece(make_piece(tmp_path), DEFAULTS).render
    assert (render.frames, render.preset) == ("pipe", "medium")
    directory = make_piece(tmp_path, '[render]\nframes = "png"\npreset = "fast"\n')
    render = load_piece(directory, DEFAULTS).render
    assert (render.frames, render.preset) == ("png", "fast")


@pytest.mark.parametrize("line", ['frames = "jpg"', 'preset = "quick"', "preset = 3", "crf = 20", 'encoder = "h265"', "nvenc_cq = 0",
                                  "nvenc_cq = 52", 'nvenc_cq = "23"'])
def test_bad_render_settings_are_errors(tmp_path, line):
    with pytest.raises(ConfigError, match="render"):
        load_piece(make_piece(tmp_path, f"[render]\n{line}\n"), DEFAULTS)


def test_x264_is_the_default_encoder_and_nvenc_is_opt_in(tmp_path):
    render = load_piece(make_piece(tmp_path), DEFAULTS).render
    assert (render.encoder, render.nvenc_cq) == ("x264", 23)
    directory = make_piece(tmp_path, '[render]\nencoder = "nvenc"\nnvenc_cq = 30\n')
    render = load_piece(directory, DEFAULTS).render
    assert (render.encoder, render.nvenc_cq) == ("nvenc", 30)
