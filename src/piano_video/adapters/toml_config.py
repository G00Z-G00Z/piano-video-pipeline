"""Read the TOML layers of a piece: channel defaults, piece.toml, command line."""

import tomllib
from pathlib import Path

from piano_video.domain.errors import ConfigError
from piano_video.domain.narration import parse_cards
from piano_video.domain.publishing import MAX_THUMBNAIL
from piano_video.domain.settings import Piece, parse_piece


def _read(path: Path) -> dict:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError:
        raise ConfigError(f"no existe {path}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"{path} no es TOML válido: {error}") from None


def _layer(path: Path) -> dict:
    """A settings file, with its image paths made relative to that file."""
    layer = _read(path)
    for section, key in (("style", "background"), ("publish", "thumbnail")):
        table = layer.get(section)
        if isinstance(table, dict) and isinstance(table.get(key), str) and table[key].strip():
            table[key] = str(path.parent.resolve() / table[key])
    return layer


def _merge(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def merged_settings(piece_dir: Path, defaults: Path, overrides: dict | None = None) -> dict:
    settings = _merge(_layer(defaults), _layer(piece_dir / "piece.toml"))
    overrides = overrides or {}
    if "file" in overrides.get("audio", {}) and isinstance(settings.get("audio"), dict):
        # offset and scale belong to the recording they were written for
        settings["audio"] = {k: v for k, v in settings["audio"].items() if k not in ("offset", "scale")}
    return _merge(settings, overrides)


def load_piece(piece_dir: Path, defaults: Path, overrides: dict | None = None) -> Piece:
    settings = merged_settings(piece_dir, defaults, overrides)
    narration = piece_dir / "narration.toml"
    cards = ()
    if narration.exists():
        entries = _read(narration)
        try:
            unknown = [key for key in entries if key != "card"]
            if unknown:
                raise ConfigError(f"clave desconocida {unknown[0]}; se esperan tarjetas [[card]]")
            cards = parse_cards(entries.get("card"))
        except ConfigError as error:
            raise ConfigError(f"{narration}: {error}") from None
    piece = parse_piece(settings, piece_dir, cards)
    # these files are part of the repository, so a wrong name is a configuration error
    if not piece.style.background.is_file():
        raise ConfigError(f"style.background: no existe {piece.style.background}")
    if piece.score and not piece.score.is_file():
        raise ConfigError(f"piece.score: no existe {piece.score}")
    if thumbnail := piece.publish.thumbnail:
        if not thumbnail.is_file():
            raise ConfigError(f"publish.thumbnail: no existe {thumbnail}")
        if thumbnail.stat().st_size > MAX_THUMBNAIL:
            raise ConfigError(f"publish.thumbnail pasa de 2 MB: {thumbnail}")
    return piece


def missing_files(piece: Piece) -> list[Path]:
    """Files needed to render that are not there (recordings are not in git)."""
    audio = piece.audio
    sound = audio.soundfont if audio.source == "synth" else piece.directory / audio.file
    return [path for path in (piece.midi, sound) if not path.is_file()]
