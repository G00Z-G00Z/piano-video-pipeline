"""Read and combine the settings layers of a piece.

Factory defaults < channel file (--config) < piece.toml < command line. A path written
in a file is relative to that file; one typed on the command line, to the current folder.
"""

import tomllib
from collections.abc import Sequence
from pathlib import Path

from piano_video.domain.errors import ConfigError, MissingFile
from piano_video.domain.narration import parse_cards
from piano_video.domain.settings import Piece, parse_piece

_PATH_KEYS = (
    ("style", "background"), ("piece", "midi"), ("piece", "score"), ("audio", "file"), ("audio", "soundfont"),
)


def _read(path: Path) -> dict:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError:
        raise MissingFile(f"no existe {path}", path) from None
    except OSError as error:
        raise ConfigError(f"no se pudo leer {path}: {error.strerror}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"{path} no es TOML válido: {error}") from None


def _resolve_paths(layer: dict, base: Path) -> dict:
    """Make the paths of one layer absolute, relative to `base`."""

    def resolve(table, key):
        if isinstance(table, dict) and isinstance(table.get(key), str) and table[key].strip():
            table[key] = str(base / table[key])

    for section, key in _PATH_KEYS:
        resolve(layer.get(section), key)
    style = layer.get("style")
    visualizer = style.get("visualizer") if isinstance(style, dict) else None
    if isinstance(visualizer, dict):
        for key in visualizer:
            if key.endswith("-path"):
                resolve(visualizer, key)
    return layer


def _layer(path: Path) -> dict:
    return _resolve_paths(_read(path), path.resolve().parent)


def merge(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def parse_set(assignments: Sequence[str]) -> dict:
    """`section.key=value` arguments as settings tables; a value that is not TOML is a text."""
    settings: dict = {}
    for assignment in assignments:
        key, separator, raw = assignment.partition("=")
        parts = key.strip().split(".")
        if not separator or not all(parts):
            raise ConfigError(
                f"--set {assignment}: usa CLAVE=VALOR, por ejemplo --set style.visualizer.show-particles=false"
            )
        try:
            parsed = tomllib.loads(f"value = {raw}")
            value = parsed["value"] if parsed.keys() == {"value"} else raw
        except tomllib.TOMLDecodeError:
            value = raw
        table = settings
        for part in parts[:-1]:
            table = table.setdefault(part, {})
            if not isinstance(table, dict):
                raise ConfigError(f"--set {assignment}: {part} ya se usó como valor en otro --set")
        table[parts[-1]] = value
    return settings


def merged_settings(
    piece_dir: Path, defaults: Path, config: Path | None = None, overrides: dict | None = None
) -> dict:
    settings = _layer(defaults)
    if config is not None:
        settings = merge(settings, _layer(config))
    if (piece_dir / "piece.toml").exists():
        settings = merge(settings, _layer(piece_dir / "piece.toml"))
    overrides = _resolve_paths(merge({}, overrides or {}), Path.cwd())
    audio = overrides.get("audio")
    if isinstance(audio, dict) and "file" in audio and isinstance(settings.get("audio"), dict):
        # offset and scale belong to the recording they were written for
        settings["audio"] = {k: v for k, v in settings["audio"].items() if k not in ("offset", "scale")}
    return merge(settings, overrides)


def load_piece(
    piece_dir: Path,
    defaults: Path,
    config: Path | None = None,
    overrides: dict | None = None,
    narration: Path | None = None,
) -> Piece:
    if not piece_dir.is_dir():
        raise MissingFile(f"no existe la carpeta de la pieza {piece_dir}", piece_dir)
    settings = merged_settings(piece_dir, defaults, config, overrides)
    cards = ()
    default_narration = piece_dir / "narration.toml"
    narration = narration or (default_narration if default_narration.exists() else None)
    if narration is not None:
        entries = _read(narration)
        try:
            unknown = [key for key in entries if key != "card"]
            if unknown:
                raise ConfigError(f"clave desconocida {unknown[0]}; se esperan tarjetas [[card]]")
            cards = parse_cards(entries.get("card"))
        except ConfigError as error:
            raise ConfigError(f"{narration}: {error}") from None
    piece = parse_piece(settings, piece_dir, cards)
    # unlike the recording, these two are never expected to be missing
    background, score = piece.style.background, piece.score
    if not background.is_file():
        raise MissingFile(f"style.background: no existe {background}", background)
    if score and not score.is_file():
        raise MissingFile(f"piece.score: no existe {score}", score)
    return piece


def missing_files(piece: Piece) -> list[Path]:
    """Files needed to render that are not there (recordings are not in git)."""
    audio = piece.audio
    sound = audio.soundfont if audio.source == "synth" else piece.directory / audio.file
    return [path for path in (piece.midi, sound) if not path.is_file()]
