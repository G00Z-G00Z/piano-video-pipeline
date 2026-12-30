import shutil
import subprocess
from pathlib import Path

import pytest

from piano_video.adapters.container import mounted_paths
from piano_video.adapters.fonts import is_installed
from piano_video.adapters.midi import read_midi, write_midi
from piano_video.cli import main
from piano_video.domain.narration import Card
from piano_video.domain.notes import Note
from piano_video.domain.output import is_persisted
from piano_video.domain.timeline import intro_warning
from piano_video.domain.visualizer import OPTIONS

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = ["--config", str(ROOT / "config" / "pipeline.toml")]


def make_piece(directory: Path, extra: str = "", card: str = "") -> str:
    text = '[piece]\ntitle = "T"\ncomposer = "C"\nmidi = "a.mid"\n'
    (directory / "piece.toml").write_text(text + extra, encoding="utf-8")
    if card:
        (directory / "narration.toml").write_text(card, encoding="utf-8")
    return str(directory)


def card(es: str = "Hola", start: float = 0, end: float = 30) -> str:
    return f'[[card]]\nstart = {start}\nend = {end}\nside = "left"\nes = "{es}"\nen = "Hi"\n'


def validate(directory: str, *flags: str) -> int:
    return main([*DEFAULTS, "validate", directory, *flags])


def test_only_paths_under_a_mount_survive_the_container():
    mounts = [Path("/"), Path("/app/output"), Path("/proc")]
    assert is_persisted(Path("/app/output"), mounts)
    assert is_persisted(Path("/app/output/piece"), mounts)
    assert not is_persisted(Path("/app/output-2"), mounts)
    assert not is_persisted(Path("/tmp/foo"), mounts)


def test_mount_points_are_read_without_the_system_ones(tmp_path):
    info = tmp_path / "mountinfo"
    info.write_text(
        "1 0 0:1 / / rw - overlay overlay rw\n"
        "2 1 0:2 / /proc rw - proc proc rw\n"
        "3 1 0:3 / /dev/shm rw - tmpfs shm rw\n"
        "4 1 8:1 /x /app/my\\040output rw - ext4 /dev/sda rw\n"
    )
    assert mounted_paths(info) == [Path("/app/my output")]


@pytest.mark.parametrize("command", [["render"], ["preview", "--at", "1"]])
def test_output_that_the_container_would_discard_is_an_error(tmp_path, capsys, monkeypatch, command):
    monkeypatch.setenv("PIANO_VIDEO_CONTAINER", "1")
    write_midi(tmp_path / "a.mid", [Note(1.0, 0.5, 60, 70)], [])
    args = [command[0], make_piece(tmp_path), *command[1:], "--output", str(tmp_path / "out")]
    assert main([*DEFAULTS, *args]) == 1
    assert "se perdería" in capsys.readouterr().err


def test_an_unwritable_output_explains_ownership(tmp_path, capsys, monkeypatch):
    def deny(*args, **kwargs):
        raise PermissionError(13, "Permission denied", "/app/output/x")

    monkeypatch.delenv("PIANO_VIDEO_CONTAINER", raising=False)
    monkeypatch.setattr("piano_video.cli.RenderPiece.__call__", deny)
    directory = make_piece(tmp_path)
    write_midi(tmp_path / "a.mid", [Note(1.0, 0.5, 60, 70)], [])
    assert main([*DEFAULTS, "render", directory, "--output", str(tmp_path)]) == 1
    error = capsys.readouterr().err
    assert "HOST_UID" in error and "HOST_GID" in error and "chown" in error


@pytest.mark.parametrize("content", [b"", b"not a midi file", b"MThd\x00\x00\x00\x06\x00\x01"])
def test_an_unreadable_midi_says_why(tmp_path, content):
    path = tmp_path / "a.mid"
    path.write_bytes(content)
    with pytest.raises(ValueError) as error:
        read_midi(path)
    assert str(error.value).split("a.mid: ", 1)[1].strip()


def test_validate_reads_the_midi(tmp_path, capsys):
    (tmp_path / "a.mid").write_bytes(b"junk")
    assert validate(make_piece(tmp_path)) == 1
    assert "a.mid" in capsys.readouterr().err


def test_validate_says_which_files_it_did_not_check(tmp_path, capsys):
    assert validate(make_piece(tmp_path)) == 0
    output = capsys.readouterr()
    assert "sin revisar" in output.out and "a.mid" in output.err


@pytest.mark.parametrize(
    "es, message",
    [("x" * 60, "parte la palabra"), ("palabra " * 120, "reparte")],
)
def test_validate_checks_that_cards_fit(tmp_path, capsys, es, message):
    assert validate(make_piece(tmp_path, card=card(es, end=90))) == 1
    error = capsys.readouterr().err
    assert message in error and "style.card" in error


def test_validate_warns_about_an_unknown_font(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("piano_video.cli.is_installed", lambda font: False)
    assert validate(make_piece(tmp_path, '[style.text]\nfont = "Nope Sans"\n')) == 0
    assert "Nope Sans" in capsys.readouterr().err


@pytest.mark.skipif(not shutil.which("fc-list"), reason="needs fontconfig")
def test_installed_fonts_are_found():
    assert is_installed("EB Garamond") and is_installed("dejavu serif")
    assert not is_installed("Nope Sans")


def test_an_early_card_lengthens_the_intro():
    assert intro_warning((Card(-3.0, 5, "left", "a", "b"),), fall=3.2) is None
    warning = intro_warning((Card(-10.0, 5, "left", "a", "b"),), fall=3.2)
    assert "-10" in warning and "6.8" in warning


def test_validate_warns_about_an_early_card(tmp_path, capsys):
    assert validate(make_piece(tmp_path, card=card(start=-20))) == 0
    assert "introducción" in capsys.readouterr().err


@pytest.mark.parametrize(
    "line, message",
    [
        ('particles-count = "many"', "particles-count"),
        ("particles-count = 2.5", "particles-count"),
        ('show-particles = "yes"', "show-particles"),
        ("color-bg = 1.0", "color-bg"),
        ("color-bg = [1.0, 0.5]", "color-bg"),
        ("flashes-size = true", "flashes-size"),
        ('quality = "BEST"', "quality"),
        ("particle-count = 3", "particles-count"),  # misspelled: suggests the right one
    ],
)
def test_validate_rejects_bad_visualizer_options(tmp_path, capsys, line, message):
    assert validate(make_piece(tmp_path, f"[style.visualizer]\n{line}\n")) == 1
    assert message in capsys.readouterr().err


@pytest.mark.skipif(not shutil.which("MIDIVisualizer"), reason="needs the pinned MIDIVisualizer")
def test_the_option_table_matches_the_pinned_renderer(tmp_path):
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(tmp_path), "XDG_CONFIG_HOME": str(tmp_path)}
    result = subprocess.run(["xvfb-run", "-a", "MIDIVisualizer", "--help"], capture_output=True, text=True, env=env)
    text = (result.stdout + result.stderr).split("Configuration options", 1)[1]
    listed = {line.split()[0][2:] for line in text.splitlines() if line.startswith("--")}
    # accepted by the config parser but left out of --help
    hidden = {"color-bg-keyboard", "color-pedal", "color-lines"}
    assert set(OPTIONS) == listed | hidden
