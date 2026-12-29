"""Load channel defaults and per-piece settings."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from piano_video.themes import StyleError, Theme, parse_theme, resolve_style

VIDEO_MODES = ("score", "tiles")
PRIVACY = ("private", "unlisted", "public")
AUDIO_SOURCES = ("synth", "file")
MAX_PIANIST = 60


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Piece:
    directory: Path
    settings: dict
    narration: tuple = ()
    theme: Theme | None = None


def _read(path: Path) -> dict:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError:
        raise ConfigError(f"no existe {path}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"{path} no es TOML válido: {error}") from None


def _merge(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _validate(settings: dict) -> None:
    def get(section: str, key: str):
        table = settings.get(section)
        if not isinstance(table, dict) or key not in table:
            raise ConfigError(f"falta {section}.{key}")
        return table[key]

    def text(section: str, key: str) -> str:
        value = get(section, key)
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"{section}.{key} debe ser un texto no vacío")
        return value

    for key in ("width", "height", "fps"):
        value = get("video", key)
        if type(value) is not int or value <= 0:
            raise ConfigError(f"video.{key} debe ser un entero positivo")
    mode = text("video", "mode")
    if mode not in VIDEO_MODES:
        raise ConfigError(f"video.mode debe ser uno de {VIDEO_MODES}")
    if text("publish", "privacy") not in PRIVACY:
        raise ConfigError(f"publish.privacy debe ser uno de {PRIVACY}")
    for section, key in (
        ("text", "language"),
        ("text", "subtitles"),
        ("piece", "title"),
        ("piece", "composer"),
        ("piece", "midi"),
    ):
        text(section, key)
    if mode == "score":
        text("piece", "score")
    text("style", "theme")
    channel = settings.get("channel", {})
    if not isinstance(channel, dict):
        raise ConfigError("channel debe ser una tabla")
    name = channel.get("pianist", "")
    if not isinstance(name, str) or len(name) > MAX_PIANIST or not name.isprintable():
        raise ConfigError(f'channel.pianist debe ser un texto de una línea, de hasta {MAX_PIANIST} caracteres ("" = sin crédito)')
    source = text("audio", "source")
    if source not in AUDIO_SOURCES:
        raise ConfigError(f"audio.source debe ser uno de {AUDIO_SOURCES}")
    text("audio", "soundfont" if source == "synth" else "file")
    for key in ("offset", "scale"):
        value = settings["audio"].get(key)
        if value is not None and type(value) not in (int, float):
            raise ConfigError(f"audio.{key} debe ser un número")
    if settings["audio"].get("scale", 1) <= 0:
        raise ConfigError("audio.scale debe ser positivo")


def load_piece(piece_dir: Path, defaults: Path, overrides: dict | None = None) -> Piece:
    layers = [_read(defaults), _read(piece_dir / "piece.toml"), overrides or {}]
    settings = _merge(_merge(layers[0], layers[1]), layers[2])
    _validate(settings)
    styles = [layer.get("style", {}) for layer in layers]
    if not all(isinstance(style, dict) for style in styles):
        raise ConfigError("style debe ser una tabla")
    try:
        # theme templates < channel defaults < piece < command line
        settings["style"] = resolve_style(styles, defaults.resolve().parent.parent / "themes")
        theme = parse_theme({k: v for k, v in settings["style"].items() if k != "theme"}, piece_dir)
    except StyleError as error:
        raise ConfigError(str(error)) from None
    from piano_video.narration import load_narration  # imports ConfigError from here

    narration = load_narration(piece_dir / "narration.toml")
    return Piece(directory=piece_dir, settings=settings, narration=narration, theme=theme)


def pianist(piece: Piece) -> str:
    return piece.settings.get("channel", {}).get("pianist", "").strip()


def missing_files(piece: Piece) -> list[Path]:
    info = piece.settings["piece"]
    names = [info["midi"]]
    if piece.settings["video"]["mode"] == "score":
        names.append(info["score"])
    paths = [piece.directory / name for name in names]
    audio = piece.settings["audio"]
    if audio["source"] == "synth":
        paths.append(Path(audio["soundfont"]))
    else:
        paths.append(piece.directory / audio["file"])
    if piece.settings["video"]["mode"] == "tiles" and piece.theme.image:
        paths.append(piece.theme.image)
    return [path for path in paths if not path.is_file()]
