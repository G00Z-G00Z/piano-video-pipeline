"""The settings of one video and the rules they must follow.

`parse_piece` takes the merged TOML tables; reading files is an adapter's job.
"""

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from piano_video.domain.errors import ConfigError
from piano_video.domain.hands import HandSection
from piano_video.domain.narration import Card
from piano_video.domain.visualizer import check_option

__all__ = [
    "AudioSettings", "CardStyle", "ConfigError", "Piece", "RenderSettings", "Style", "TextStyle", "VideoFormat",
    "parse_piece",
]

MAX_PIANIST = 60
AUDIO_SOURCES = ("synth", "file")
# when the notes of each hand get their own color (see application.render)
HAND_SPLITS = ("auto", "pitch", "smart", "off")
# how frames travel from MIDIVisualizer to ffmpeg: raw through a pipe, or PNG files on disk
FRAME_TRANSPORTS = ("pipe", "png")
# x264 runs on the CPU; nvenc on an NVIDIA card: faster, and bigger files for the same quality
ENCODERS = ("x264", "nvenc")
PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow")

# What the timing and the text layout need from MIDIVisualizer; always written to its config.
VISUALIZER_BASE = {"keyboard-size": 0.25, "time-scale": 0.5, "min-key": 21, "max-key": 108}
# MIDIVisualizer options the app sets itself: changing them would break sync, layout or export.
CONTROLLED = frozenset(
    "preroll postroll bg-img-path show-bg-img scroll-speed scroll-reverse scroll-horizontal loop "
    "sets-mode colors-per-set sets-separator-key sets-separator-control-points filter-hide-channels "
    "filter-show-channels filter-hide-tracks filter-show-tracks export format framerate bitrate size "
    "position midi config device hide-window fullscreen transparency forbid-transparency out-alpha "
    "png-alpha fix-premultiply help version".split()
)


@dataclass(frozen=True)
class VideoFormat:
    width: int
    height: int
    fps: int


@dataclass(frozen=True)
class TextStyle:
    font: str = "EB Garamond"
    color: str = "#f8f1dc"
    accent: str = "#e0b458"
    title_size: int = 100  # pixels at 1080p, like every size below
    composer_size: int = 48
    credit_size: int = 32


@dataclass(frozen=True)
class CardStyle:
    es_size: int = 42
    en_size: int = 28
    width: int = 460
    box_color: str = "#000000"
    box_opacity: float = 0.45


@dataclass(frozen=True)
class Style:
    background: Path
    left: str
    right: str
    text: TextStyle = TextStyle()
    card: CardStyle = CardStyle()
    visualizer: Mapping = field(default_factory=lambda: dict(VISUALIZER_BASE))
    split: str = "auto"  # one of HAND_SPLITS
    sections: tuple[HandSection, ...] = ()  # manual corrections of the hands


@dataclass(frozen=True)
class AudioSettings:
    source: str  # "synth" or "file"
    soundfont: Path | None = None
    file: Path | None = None
    offset: float | None = None  # audio second where MIDI second 0 falls
    scale: float | None = None


@dataclass(frozen=True)
class RenderSettings:
    """How the video is produced; none of it is about what it looks like."""

    frames: str = "pipe"  # one of FRAME_TRANSPORTS
    preset: str = "medium"  # x264: faster presets give up compression
    encoder: str = "x264"  # one of ENCODERS
    nvenc_cq: int = 23  # nvenc quality: lower is better and bigger


@dataclass(frozen=True)
class Piece:
    directory: Path
    title: str
    composer: str
    pianist: str
    midi: Path
    score: Path | None
    video: VideoFormat
    audio: AudioSettings
    style: Style
    cards: tuple[Card, ...] = ()
    render: RenderSettings = RenderSettings()


_TEXT_KEYS = ("font", "color", "accent", "title_size", "composer_size", "credit_size")
_CARD_KEYS = ("es_size", "en_size", "width", "box_color", "box_opacity")
_SCHEMA = {
    "channel": ("pianist",),
    "video": ("width", "height", "fps"),
    "render": ("frames", "preset", "encoder", "nvenc_cq"),
    "piece": ("title", "composer", "midi", "score"),
    "audio": ("source", "soundfont", "file", "offset", "scale"),
    "style": ("background", "hands", "text", "card", "visualizer"),
    "style.hands": ("left", "right", "split", "section"),
    "style.text": _TEXT_KEYS,
    "style.card": _CARD_KEYS,
}


# the command line options that can stand in for piece.toml
_OPTIONS = {"piece.title": "--title", "piece.composer": "--composer", "piece.midi": "--midi"}


def _table(settings: Mapping, name: str) -> Mapping:
    value = settings
    for part in name.split("."):
        value = value.get(part, {})
        if not isinstance(value, Mapping):
            raise ConfigError(f"{name} debe ser una tabla")
    return value


def _check_keys(settings: Mapping) -> None:
    top = {name for name in _SCHEMA if "." not in name}
    for key in settings:
        if key not in top:
            raise ConfigError(f"sección desconocida: {key}")
    for name, keys in _SCHEMA.items():
        for key in _table(settings, name):
            if key not in keys:
                raise ConfigError(f"clave desconocida: {name}.{key}")


def _required(settings: Mapping, section: str, key: str):
    table = _table(settings, section)
    if key not in table:
        name = f"{section}.{key}"
        option = _OPTIONS.get(name)
        raise ConfigError(f"falta {name}" + (f": escríbelo en piece.toml o usa {option}" if option else ""))
    return table[key]


def _text(value, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ConfigError(f"{name} debe ser un texto de una línea, no vacío")
    return value


def _positive(value, name: str) -> int:
    if type(value) is not int or value <= 0:
        raise ConfigError(f"{name} debe ser un entero positivo")
    return value


def _number(value, name: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ConfigError(f"{name} debe ser un número")
    return float(value)


def _color(value, name: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ConfigError(f'{name} debe ser un color "#rrggbb"')
    return value


def _video(settings: Mapping) -> VideoFormat:
    values = {k: _positive(_required(settings, "video", k), f"video.{k}") for k in _SCHEMA["video"]}
    for key in ("width", "height"):
        if values[key] % 2:
            raise ConfigError(f"video.{key} debe ser par (lo exige H.264)")
    return VideoFormat(**values)


def _render(settings: Mapping) -> RenderSettings:
    table = _table(settings, "render")
    for key, allowed in (("frames", FRAME_TRANSPORTS), ("preset", PRESETS), ("encoder", ENCODERS)):
        if key in table and table[key] not in allowed:
            raise ConfigError(f"render.{key} debe ser uno de {allowed}")
    cq = table.get("nvenc_cq", RenderSettings.nvenc_cq)
    if type(cq) is not int or not 1 <= cq <= 51:
        raise ConfigError("render.nvenc_cq debe ser un entero de 1 a 51")
    return RenderSettings(**table)


def _audio(settings: Mapping) -> AudioSettings:
    source = _required(settings, "audio", "source")
    if source not in AUDIO_SOURCES:
        raise ConfigError(f"audio.source debe ser uno de {AUDIO_SOURCES}")
    audio = _table(settings, "audio")
    name = "soundfont" if source == "synth" else "file"
    path = Path(_text(_required(settings, "audio", name), f"audio.{name}"))
    numbers = {k: _number(audio[k], f"audio.{k}") for k in ("offset", "scale") if k in audio}
    if numbers.get("scale", 1) <= 0:
        raise ConfigError("audio.scale debe ser positivo")
    if source == "file" and "scale" in numbers and "offset" not in numbers:
        raise ConfigError("audio.scale necesita audio.offset (sin él se estiman los dos)")
    return AudioSettings(source, **{name: path}, **numbers)


def _visualizer(table: Mapping) -> dict:
    """Any MIDIVisualizer option, with the type the renderer expects."""
    for key, value in table.items():
        name = f"style.visualizer.{key}"
        if not re.fullmatch(r"[a-z][a-z0-9-]*", key):
            raise ConfigError(f"{name}: no es un nombre de opción de MIDIVisualizer")
        if key in CONTROLLED:
            raise ConfigError(f"{name}: esta opción la controla el programa y no se puede cambiar")
        check_option(key, value)
    merged = {**VISUALIZER_BASE, **table}
    if not 0 <= _number(merged["keyboard-size"], "style.visualizer.keyboard-size") <= 0.6:
        raise ConfigError("style.visualizer.keyboard-size debe estar entre 0 y 0.6")
    if not 0.05 <= _number(merged["time-scale"], "style.visualizer.time-scale") <= 10:
        raise ConfigError("style.visualizer.time-scale debe estar entre 0.05 y 10")
    if merged["max-key"] - merged["min-key"] < 12:
        raise ConfigError("style.visualizer.max-key debe estar al menos 12 notas arriba de min-key")
    return merged


def _sections(value) -> tuple[HandSection, ...]:
    name = "style.hands.section"
    if not isinstance(value, list) or not all(isinstance(item, Mapping) for item in value):
        raise ConfigError(f"{name} debe escribirse como [[{name}]]")
    sections = []
    for number, table in enumerate(value, 1):
        where = f"{name} {number}"
        for key in table:
            if key not in ("start", "end", "split"):
                raise ConfigError(f"clave desconocida: {name}.{key}")
        for key in ("start", "end", "split"):
            if key not in table:
                raise ConfigError(f"falta {key} en {where}")
        start = _number(table["start"], f"{where}: start")
        end = _number(table["end"], f"{where}: end")
        if not 0 <= start < end:
            raise ConfigError(f"{where}: start no puede ser negativo y end debe ser mayor que start")
        split = table["split"]
        if type(split) is not int or not 0 <= split <= 128:
            raise ConfigError(f"{where}: split debe ser una nota MIDI, un entero de 0 a 128")
        sections.append(HandSection(start, end, split))
    ordered = sorted(sections, key=lambda s: s.start)
    for before, after in zip(ordered, ordered[1:]):
        if after.start < before.end:
            raise ConfigError(f"{name}: las secciones que empiezan en {before.start} y {after.start} s se traslapan")
    return tuple(ordered)


def _style(settings: Mapping) -> Style:
    hands = {k: _color(_required(settings, "style.hands", k), f"style.hands.{k}") for k in ("left", "right")}

    split = _table(settings, "style.hands").get("split", "auto")
    if split not in HAND_SPLITS:
        raise ConfigError(f"style.hands.split debe ser uno de {HAND_SPLITS}")

    text_values = {}
    for key, value in _table(settings, "style.text").items():
        name = f"style.text.{key}"
        if key in ("color", "accent"):
            text_values[key] = _color(value, name)
        elif key == "font":
            text_values[key] = _text(value, name)
            if any(c in value for c in ",{}\\"):
                raise ConfigError(f"{name} no puede llevar comas, llaves ni diagonales")
        else:
            text_values[key] = _positive(value, name)

    card_values = {}
    for key, value in _table(settings, "style.card").items():
        name = f"style.card.{key}"
        if key == "box_color":
            card_values[key] = _color(value, name)
        elif key == "box_opacity":
            card_values[key] = _number(value, name)
            if not 0 <= value <= 1:
                raise ConfigError(f"{name} debe estar entre 0 y 1")
        else:
            card_values[key] = _positive(value, name)

    background = Path(_text(_required(settings, "style", "background"), "style.background"))
    return Style(
        background=background,
        **hands,
        text=TextStyle(**text_values),
        card=CardStyle(**card_values),
        visualizer=_visualizer(_table(settings, "style.visualizer")),
        split=split,
        sections=_sections(_table(settings, "style.hands").get("section", [])),
    )


def parse_piece(settings: Mapping, directory: Path, cards: tuple[Card, ...] = ()) -> Piece:
    _check_keys(settings)
    pianist = _table(settings, "channel").get("pianist", "")
    if not isinstance(pianist, str) or len(pianist) > MAX_PIANIST or not pianist.isprintable():
        raise ConfigError(
            f'channel.pianist debe ser un texto de una línea, de hasta {MAX_PIANIST} caracteres ("" = sin crédito)'
        )
    info = {k: _text(_required(settings, "piece", k), f"piece.{k}") for k in ("title", "composer", "midi")}
    score = _table(settings, "piece").get("score")
    return Piece(
        directory=directory,
        title=info["title"],
        composer=info["composer"],
        pianist=pianist.strip(),
        midi=directory / info["midi"],
        score=directory / _text(score, "piece.score") if score is not None else None,
        video=_video(settings),
        audio=_audio(settings),
        style=_style(settings),
        cards=cards,
        render=_render(settings),
    )
