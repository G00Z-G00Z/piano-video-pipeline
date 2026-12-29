from pathlib import Path

from piano_video.cli import main

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = ["--config", str(ROOT / "config" / "pipeline.toml")]


def make_piece(tmp_path: Path, extra: str = "", score: bool = True) -> str:
    text = '[piece]\ntitle = "T"\ncomposer = "C"\nmidi = "a.mid"\n'
    if score:
        text += 'score = "a.musicxml"\n'
    (tmp_path / "piece.toml").write_text(text + extra, encoding="utf-8")
    return str(tmp_path)


def test_example_piece_is_valid():
    assert main([*DEFAULTS, "validate", str(ROOT / "pieces" / "arabesque")]) == 0


def test_score_mode_requires_score(tmp_path):
    assert main([*DEFAULTS, "validate", make_piece(tmp_path, score=False)]) == 1


def test_piece_overrides_defaults(tmp_path, capsys):
    piece = make_piece(tmp_path, '[video]\nmode = "tiles"\n', score=False)
    assert main([*DEFAULTS, "show", piece]) == 0
    out = capsys.readouterr().out
    assert '"mode": "tiles"' in out
    assert '"fps": 30' in out


def test_invalid_value_is_rejected(tmp_path):
    piece = make_piece(tmp_path, "[video]\nfps = 0\n")
    assert main([*DEFAULTS, "validate", piece]) == 1


def test_files_flag_reports_missing_files(tmp_path, capsys):
    assert main([*DEFAULTS, "validate", make_piece(tmp_path), "--files"]) == 1
    assert "a.mid" in capsys.readouterr().err
