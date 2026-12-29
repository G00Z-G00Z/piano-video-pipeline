from pathlib import Path

import pytest

from piano_video.cli import main

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = ["--config", str(ROOT / "config" / "pipeline.toml")]


def make_piece(tmp_path: Path, extra: str = "", score: bool = True) -> str:
    text = '[piece]\ntitle = "T"\ncomposer = "C"\nmidi = "a.mid"\n'
    if score:
        text += 'score = "a.musicxml"\n'
    (tmp_path / "piece.toml").write_text(text + extra, encoding="utf-8")
    return str(tmp_path)


@pytest.mark.parametrize("value", ["3", '"a\\nb"', f'"{"x" * 61}"'])
def test_bad_pianist_name_is_rejected(tmp_path, capsys, value):
    piece = make_piece(tmp_path, f"[channel]\npianist = {value}\n")
    assert main([*DEFAULTS, "validate", piece]) == 1
    assert "channel.pianist" in capsys.readouterr().err


def test_piece_overrides_or_removes_the_pianist(tmp_path):
    from piano_video.config import load_piece, pianist

    config = ROOT / "config" / "pipeline.toml"
    make_piece(tmp_path)
    assert pianist(load_piece(tmp_path, config))
    for name in ("Otra Persona", ""):
        make_piece(tmp_path, f'[channel]\npianist = "{name}"\n')
        assert pianist(load_piece(tmp_path, config)) == name


def test_example_piece_is_valid():
    assert main([*DEFAULTS, "validate", str(ROOT / "pieces" / "arabesque")]) == 0


def test_score_mode_requires_score(tmp_path):
    assert main([*DEFAULTS, "validate", make_piece(tmp_path, score=False)]) == 1


def test_piece_overrides_defaults(tmp_path, capsys):
    piece = make_piece(tmp_path, '[video]\nmode = "tiles"\n', score=False)
    assert main([*DEFAULTS, "show", piece]) == 0
    out = capsys.readouterr().out
    assert '"mode": "tiles"' in out
    assert '"fps": 60' in out


def test_invalid_value_is_rejected(tmp_path):
    piece = make_piece(tmp_path, "[video]\nfps = 0\n")
    assert main([*DEFAULTS, "validate", piece]) == 1


def test_files_flag_reports_missing_files(tmp_path, capsys):
    assert main([*DEFAULTS, "validate", make_piece(tmp_path), "--files"]) == 1
    assert "a.mid" in capsys.readouterr().err


def test_render_rejects_unknown_mode(tmp_path):
    import pytest

    with pytest.raises(SystemExit):
        main([*DEFAULTS, "render", make_piece(tmp_path), "--mode", "bogus"])


def test_render_reports_missing_files(tmp_path, capsys):
    out = tmp_path / "out"
    assert main([*DEFAULTS, "render", make_piece(tmp_path), "--output", str(out)]) == 1
    assert "a.mid" in capsys.readouterr().err


def test_render_mode_override_skips_score_requirement(tmp_path, capsys):
    piece = make_piece(tmp_path, score=False)
    assert main([*DEFAULTS, "render", piece, "--mode", "tiles"]) == 1
    err = capsys.readouterr().err
    assert "a.mid" in err and "score" not in err


def test_synthesize_failure_raises_runtime_error_with_stderr(tmp_path, monkeypatch):
    import subprocess

    import pytest

    from piano_video import audio

    soundfont = tmp_path / "piano.sf2"
    soundfont.write_bytes(b"")

    def fail(command, **kwargs):
        raise subprocess.CalledProcessError(1, command, stderr=b"fluidsynth: bad soundfont\n")

    monkeypatch.setattr(audio.shutil, "which", lambda _: "/usr/bin/fluidsynth")
    monkeypatch.setattr(audio.subprocess, "run", fail)
    with pytest.raises(RuntimeError, match="bad soundfont"):
        audio.synthesize(tmp_path / "a.mid", soundfont, tmp_path / "a.wav")


def test_file_audio_requires_the_file_but_not_the_soundfont(tmp_path, capsys):
    piece = make_piece(tmp_path, '[audio]\nsource = "file"\nfile = "take.mp3"\n')
    assert main([*DEFAULTS, "validate", piece, "--files"]) == 1
    err = capsys.readouterr().err
    assert "take.mp3" in err and ".sf2" not in err


def test_file_source_needs_a_file_name(tmp_path):
    assert main([*DEFAULTS, "validate", make_piece(tmp_path, '[audio]\nsource = "file"\n')]) == 1


def test_cli_audio_overrides_the_piece(tmp_path, capsys):
    piece = make_piece(tmp_path, score=False)
    args = ["render", piece, "--mode", "tiles", "--audio", str(tmp_path / "x.wav")]
    assert main([*DEFAULTS, *args]) == 1
    assert "x.wav" in capsys.readouterr().err


def test_audio_offset_is_rejected_with_synth_audio(tmp_path, capsys):
    piece = make_piece(tmp_path, score=False)
    args = ["render", piece, "--mode", "tiles", "--audio-offset", "1.5"]
    assert main([*DEFAULTS, *args]) == 1
    assert "--audio-offset" in capsys.readouterr().err
