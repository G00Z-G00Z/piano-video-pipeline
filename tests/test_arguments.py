"""The contract of specs/002-cli-instalable/contracts/cli.md: layers, --json and exit codes."""

import json
import os
from pathlib import Path

import pytest

from piano_video import arguments
from piano_video.adapters.midi import write_midi
from piano_video.adapters.toml_config import load_piece, parse_set
from piano_video.application.render import RenderResult
from piano_video.cli import main
from piano_video.domain.errors import ConfigError
from piano_video.domain.notes import Note

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = ROOT / "config" / "pipeline.toml"
# a stand-in soundfont: the real one is only in the image
ARGS = ["--set", "audio.soundfont=sf.sf2", "--title", "T", "--composer", "C", "--midi"]


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    """A current folder with a piece without piece.toml and a MIDI outside it."""
    (tmp_path / "vals").mkdir()
    write_midi(tmp_path / "take.mid", [Note(1.0, 0.5, 60, 70)], [])
    (tmp_path / "sf.sf2").write_bytes(b"")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PIANO_VIDEO_CONTAINER", raising=False)
    return tmp_path


def settings(capsys, *args: str) -> dict:
    assert main(["show", "vals", *ARGS, "take.mid", *args, "--json"]) == 0
    return json.loads(capsys.readouterr().out)["settings"]


def test_a_piece_needs_no_piece_toml(workspace, capsys):
    shown = settings(capsys)
    assert shown["midi"] == str(workspace / "take.mid") and shown["audio"]["source"] == "synth"


def test_each_layer_wins_over_the_previous_one(workspace, capsys):
    (workspace / "channel").mkdir()
    (workspace / "channel" / "canal.toml").write_text(
        '[video]\nfps = 24\nwidth = 640\nheight = 360\n[style]\nbackground = "bg.png"\n', encoding="utf-8"
    )
    (workspace / "channel" / "bg.png").write_bytes(b"")
    (workspace / "vals" / "piece.toml").write_text("[video]\nfps = 25\nwidth = 800\n", encoding="utf-8")
    shown = settings(capsys, "--config", "channel/canal.toml", "--fps", "15")
    assert shown["video"] == {"width": 800, "height": 360, "fps": 15}
    assert shown["style"]["background"] == str(workspace / "channel" / "bg.png")


def test_every_named_option_reaches_its_setting(workspace, capsys):
    (workspace / "bg.png").write_bytes(b"")
    (workspace / "s.musicxml").write_bytes(b"")
    (workspace / "n.toml").write_text(
        '[[card]]\nstart = 0\nend = 9\nside = "left"\nes = "Hola"\nen = "Hi"\n', encoding="utf-8"
    )
    shown = settings(
        capsys, "--score", "s.musicxml", "--narration", "n.toml", "--pianist", "Ana", "--audio", "a.wav",
        "--audio-offset", "-1.5", "--background", "bg.png", "--speed", "0.4", "--hands", "pitch",
        "--left-color", "#000000", "--right-color", "#ffffff", "--font", "DejaVu Serif",
        "--width", "640", "--height", "360", "--fps", "15",
    )
    assert shown["score"] == str(workspace / "s.musicxml") and shown["cards"][0]["es"] == "Hola"
    assert shown["pianist"] == "Ana"
    assert shown["audio"]["file"] == str(workspace / "a.wav") and shown["audio"]["offset"] == -1.5
    style = shown["style"]
    assert style["background"] == str(workspace / "bg.png") and style["visualizer"]["time-scale"] == 0.4
    assert (style["split"], style["left"], style["right"]) == ("pitch", "#000000", "#ffffff")
    assert style["text"]["font"] == "DejaVu Serif"
    assert shown["video"] == {"width": 640, "height": 360, "fps": 15}


def test_set_changes_any_key_and_named_options_win(workspace, capsys):
    (workspace / "bg.png").write_bytes(b"")
    shown = settings(
        capsys, "--set", "style.visualizer.show-particles=false", "--set", "style.hands.left=#000000",
        "--set", "style.background=bg.png", "--set", "video.fps=10", "--fps", "15",
    )
    assert shown["style"]["visualizer"]["show-particles"] is False
    assert shown["style"]["left"] == "#000000" and shown["video"]["fps"] == 15
    assert shown["style"]["background"] == str(workspace / "bg.png")


def test_set_reads_toml_and_falls_back_to_text():
    parsed = parse_set(["a.b=[1, 2]", "a.c=Ana María", 'a.d="1"', "a.e=1\nf = 2"])
    assert parsed == {"a": {"b": [1, 2], "c": "Ana María", "d": "1", "e": "1\nf = 2"}}
    for wrong in ("video.fps", "=1", "a..b=1"):
        with pytest.raises(ConfigError, match="CLAVE=VALOR"):
            parse_set([wrong])
    with pytest.raises(ConfigError, match="ya se usó"):
        parse_set(["a=1", "a.b=2"])


def test_a_midi_named_in_the_channel_file_is_relative_to_it(tmp_path):
    (tmp_path / "vals").mkdir()
    (tmp_path / "canal.toml").write_text('[piece]\ntitle="T"\ncomposer="C"\nmidi="m.mid"\n', encoding="utf-8")
    assert load_piece(tmp_path / "vals", DEFAULTS, tmp_path / "canal.toml").midi == tmp_path / "m.mid"


@pytest.mark.parametrize(
    "args, message",
    [
        (["render"], "faltan argumentos: PIEZA"),
        (["preview", "vals"], "faltan argumentos: --at"),
        (["render", "vals", "--fps", "x"], "número entero"),
        (["render", "vals", "--hands", "both"], "opciones"),
        (["render", "vals", "--tit", "x"], "argumentos desconocidos"),
        (["borrar", "vals"], "valor no válido"),
        (["render", "nada"], "no existe la carpeta"),
        (["render", "vals"], "--title"),
        (["validate", "vals", *ARGS, "take.mid", "--narration", "no.toml"], "no.toml"),
        (["render", "vals", *ARGS, "take.mid", "--gpu", "intel"], "compose.gpu"),
    ],
)
def test_wrong_input_exits_2_with_one_json_object(workspace, capsys, monkeypatch, args, message):
    monkeypatch.delenv("PIANO_VIDEO_VGL_DEVICE", raising=False)
    assert main([*args, "--json"]) == 2
    captured = capsys.readouterr()
    body = json.loads(captured.out)
    assert body["ok"] is False and message in body["error"] and body["command"] == args[0]
    assert "Traceback" not in captured.err


def fake_render(monkeypatch, outcome):
    def call(self, piece, target, at=None):
        print("progreso")  # must not reach stdout with --json
        self._warn("algo raro")
        if isinstance(outcome, BaseException):
            raise outcome
        return RenderResult(target / "vals.mp4", 12.3456, piece.title, piece.composer, piece.pianist, ())

    monkeypatch.setattr("piano_video.cli.RenderPiece.__call__", call)
    monkeypatch.setattr("piano_video.cli.is_installed", lambda font: True)


def test_render_json_reports_the_result(workspace, capsys, monkeypatch):
    fake_render(monkeypatch, None)
    assert main(["render", "vals", *ARGS, "take.mid", "--json"]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {
        "ok": True, "command": "render", "output": str(workspace / "output" / "vals" / "vals.mp4"),
        "duration": 12.346, "title": "T", "composer": "C", "pianist": "", "warnings": ["algo raro"],
    }
    assert "progreso" in captured.err


def test_without_json_the_last_line_is_the_output(workspace, capsys, monkeypatch):
    fake_render(monkeypatch, None)
    assert main(["render", "vals", *ARGS, "take.mid"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == f"ok: {workspace}/output/vals/vals.mp4"


@pytest.mark.parametrize(
    "failure, code, message",
    [
        (RuntimeError("ffmpeg falló"), 1, "ffmpeg falló"),
        (OSError(28, "No space left on device"), 1, "No space"),
        (KeyError("x"), 1, "error inesperado"),
        (KeyboardInterrupt(), 130, "interrumpido"),
    ],
)
def test_a_failed_render_has_its_own_code(workspace, capsys, monkeypatch, failure, code, message):
    fake_render(monkeypatch, failure)
    assert main(["render", "vals", *ARGS, "take.mid", "--json"]) == code
    captured = capsys.readouterr()
    body = json.loads(captured.out)
    assert message in body["error"] and body["warnings"] == ["algo raro"]
    assert "Traceback" not in captured.err


def test_verbose_shows_the_traceback(workspace, capsys, monkeypatch):
    fake_render(monkeypatch, RuntimeError("x"))
    assert main(["render", "vals", *ARGS, "take.mid", "--verbose"]) == 1
    assert "Traceback" in capsys.readouterr().err


def test_a_linked_piece_keeps_its_name(workspace, capsys, monkeypatch):
    fake_render(monkeypatch, None)
    os.symlink(workspace / "vals", workspace / "mi vals")
    assert main(["render", "mi vals", *ARGS, "take.mid"]) == 0
    assert "output/mi vals/" in capsys.readouterr().out


def test_an_unmounted_file_suggests_mount(workspace, capsys, monkeypatch):
    monkeypatch.setenv("PIANO_VIDEO_LAUNCHER", "1")
    monkeypatch.setattr("piano_video.cli.mounted_paths", lambda: [workspace])
    assert main(["validate", "vals", *ARGS, "take.mid", "--background", "/elsewhere/bg.png"]) == 2
    assert "--mount" in capsys.readouterr().err
    assert main(["validate", "vals", *ARGS, "take.mid", "--background", "bg.png"]) == 2
    assert "--mount" not in capsys.readouterr().err


def test_version_is_the_package_one(capsys):
    with pytest.raises(SystemExit) as stop:
        arguments.build_parser().parse_args(["--version"])
    assert stop.value.code == 0 and capsys.readouterr().out.startswith("piano-video 0.")
