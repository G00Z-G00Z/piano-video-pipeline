from pathlib import Path

import pytest

from piano_video.cli import main

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = ["--config", str(ROOT / "config" / "pipeline.toml")]


def make_piece(tmp_path: Path, extra: str = "") -> str:
    text = '[piece]\ntitle = "T"\ncomposer = "C"\nmidi = "a.mid"\n'
    (tmp_path / "piece.toml").write_text(text + extra, encoding="utf-8")
    return str(tmp_path)


def test_validate_the_example_piece():
    assert main([*DEFAULTS, "validate", str(ROOT / "pieces" / "arabesque")]) == 0


def test_show_prints_the_merged_settings(tmp_path, capsys):
    assert main([*DEFAULTS, "show", make_piece(tmp_path)]) == 0
    assert '"fps": 60' in capsys.readouterr().out


@pytest.mark.parametrize("command", [["validate", "--files"], ["render"], ["preview", "--at", "1"]])
def test_missing_files_are_reported(tmp_path, capsys, command):
    assert main([*DEFAULTS, command[0], make_piece(tmp_path), *command[1:]]) == 1
    assert "a.mid" in capsys.readouterr().err


def test_command_line_audio_is_required_to_exist(tmp_path, capsys):
    args = ["render", make_piece(tmp_path), "--audio", str(tmp_path / "x.wav")]
    assert main([*DEFAULTS, *args]) == 1
    assert "x.wav" in capsys.readouterr().err


def test_audio_offset_is_rejected_with_synth_audio(tmp_path, capsys):
    assert main([*DEFAULTS, "render", make_piece(tmp_path), "--audio-offset", "1.5"]) == 1
    assert "--audio-offset" in capsys.readouterr().err
