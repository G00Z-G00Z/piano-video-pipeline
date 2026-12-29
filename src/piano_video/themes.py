"""Look of the falling-notes renderer.

A theme is a complete look in `themes/<name>.toml`. `[style]` tables in
config/pipeline.toml and then in the piece.toml override any of its values.
"""

import colorsys
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

RGB = tuple[int, int, int]

DEFAULT_THEMES_DIR = Path("themes")
DECORATIONS = ("none", "night", "arabesque")
DEFAULT_STRENGTH = {"night": 1.0, "arabesque": 0.5}  # when decoration_strength is not set
HIT_LINES = ("rainbow", "off")


class StyleError(ValueError):
    pass


def hsv(hue: float, saturation: float, value: float) -> RGB:
    red, green, blue = colorsys.hsv_to_rgb((hue % 360) / 360, saturation, value)
    return round(red * 255), round(green * 255), round(blue * 255)


@dataclass(frozen=True)
class Hand:
    """Note colors: either a list of colors (one = flat) or a hue sweep, over a pitch range."""

    colors: tuple[RGB, ...] = ()
    hue: tuple[float, float] | None = None
    range: tuple[int, int] = (21, 108)
    accent_color: RGB | None = None

    def color(self, pitch: int) -> RGB:
        if len(self.colors) == 1:
            return self.colors[0]
        low, high = self.range
        position = min(max((pitch - low) / (high - low), 0), 1)
        if self.hue is not None:
            start, end = self.hue
            return hsv(start + (end - start) * position, 0.82, 1.0)
        place = position * (len(self.colors) - 1)
        index = min(int(place), len(self.colors) - 2)
        pair = zip(self.colors[index], self.colors[index + 1])
        return tuple(round(a + (b - a) * (place - index)) for a, b in pair)

    @property
    def accent(self) -> RGB:
        """The one color that stands for the hand."""
        return self.accent_color or self.color(sum(self.range) // 2)


@dataclass(frozen=True)
class Theme:
    hands: dict[str, Hand]
    background: tuple[RGB, RGB]  # top, bottom
    decoration: str
    hit_line: str | RGB  # "rainbow", "off" or a color
    sparks: int
    spark_life: float
    glow: float
    glow_size: float
    key_halo: bool
    beams: bool
    rings: bool
    decoration_strength: float = 1.0  # how visible the decoration is, 0 to 1
    image: Path | None = None  # picture that replaces the background gradient
    dim: float = 0.0

    def color(self, pitch: int, hand: str) -> RGB:
        return self.hands[hand].color(pitch)


# validators: each returns the parsed value or raises ValueError


def _color(value) -> RGB:
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f'debe ser un color "#rrggbb", no {value!r}')
    return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))


def _colors(value) -> tuple[RGB, ...]:
    if not isinstance(value, list) or not value:
        raise ValueError("debe ser una lista de uno o más colores")
    return tuple(_color(item) for item in value)


def _pair(value, kinds: tuple[type, ...], message: str) -> tuple:
    if not (isinstance(value, list) and len(value) == 2 and all(type(v) in kinds for v in value)):
        raise ValueError(message)
    return value[0], value[1]


def _hue(value):
    return _pair(value, (int, float), "debe ser [tono_inicial, tono_final] en grados")


def _range(value):
    message = "debe ser [nota_baja, nota_alta] (números MIDI, en orden)"
    low, high = _pair(value, (int,), message)
    if low >= high:
        raise ValueError(message)
    return low, high


def _number(minimum: float, maximum: float, kinds: tuple[type, ...] = (int, float)):
    def parse(value):
        if type(value) not in kinds or not minimum <= value <= maximum:
            kind = "entero" if kinds == (int,) else "número"
            raise ValueError(f"debe ser un {kind} entre {minimum} y {maximum}")
        return value

    return parse


def _boolean(value):
    if type(value) is not bool:
        raise ValueError("debe ser true o false")
    return value


def _decoration(value):
    if value not in DECORATIONS:
        raise ValueError(f"debe ser uno de: {', '.join(DECORATIONS)}")
    return value


def _hit_line(value):
    if value in HIT_LINES:
        return value
    try:
        return _color(value)
    except ValueError:
        raise ValueError(f'debe ser "rainbow", "off" o un color "#rrggbb", no {value!r}') from None


def _image(value):
    """A picture inside the piece folder; "" means none."""
    if not isinstance(value, str):
        raise ValueError("debe ser el nombre de un archivo")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("debe ser una ruta relativa dentro de la carpeta de la pieza")
    return value


HAND = {"colors": _colors, "hue": _hue, "range": _range, "accent": _color}
SCHEMA = {
    "decoration": _decoration,
    "decoration_strength": _number(0, 1),
    "hit_line": _hit_line,
    "hands": {"right": HAND, "left": HAND},
    "background": {"top": _color, "bottom": _color, "image": _image, "dim": _number(0, 1)},
    "effects": {
        "sparks": _number(0, 80, (int,)),
        "spark_life": _number(0.1, 3),
        "glow": _number(0, 1),
        "glow_size": _number(1, 40),
        "key_halo": _boolean,
        "beams": _boolean,
        "rings": _boolean,
    },
}
OPTIONAL = {"decoration_strength", "colors", "hue", "range", "accent", "image", "dim"}


def _parse(value, schema: dict, path: str) -> dict:
    if not isinstance(value, dict):
        raise StyleError(f"{path} debe ser una tabla")
    unknown = sorted(set(value) - set(schema))
    if unknown:
        raise StyleError(f"{path}.{unknown[0]} no existe; opciones: {', '.join(schema)}")
    parsed = {}
    for key, rule in schema.items():
        name = f"{path}.{key}"
        if key not in value:
            if key in OPTIONAL:
                continue
            raise StyleError(f"falta {name}")
        if isinstance(rule, dict):
            parsed[key] = _parse(value[key], rule, name)
        else:
            try:
                parsed[key] = rule(value[key])
            except ValueError as error:
                raise StyleError(f"{name} {error}") from None
    return parsed


def parse_theme(style: dict, directory: Path | None = None) -> Theme:
    """Turn a complete style table into a Theme; `directory` is the piece folder."""
    parsed = _parse(style, SCHEMA, "style")
    hands = {}
    for side, hand in parsed["hands"].items():
        name = f"style.hands.{side}"
        if ("colors" in hand) == ("hue" in hand):
            raise StyleError(f"{name} necesita colors o hue (solo uno de los dos)")
        if (len(hand.get("colors", ())) != 1) and "range" not in hand:
            raise StyleError(f"falta {name}.range (el color cambia con la altura)")
        accent = hand.pop("accent", None)
        hands[side] = Hand(**hand, accent_color=accent)
    background = parsed["background"]
    image = background.get("image")
    return Theme(
        hands=hands,
        background=(background["top"], background["bottom"]),
        decoration=parsed["decoration"],
        decoration_strength=parsed.get("decoration_strength", DEFAULT_STRENGTH.get(parsed["decoration"], 1.0)),
        hit_line=parsed["hit_line"],
        image=(directory or Path()) / image if image else None,
        dim=background.get("dim", 0.0),
        **parsed["effects"],
    )


def merge_style(base: dict, override: dict) -> dict:
    """One layer on top of another, table by table. Giving a hand `colors` or `hue`
    replaces whichever the layer below used, along with its accent."""
    merged = dict(base)
    if "colors" in override or "hue" in override:
        for key in ("colors", "hue", "accent"):
            merged.pop(key, None)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_style(merged[key], value)
        else:
            merged[key] = value
    return merged


def theme_names(themes_dir: Path = DEFAULT_THEMES_DIR) -> list[str]:
    return sorted(p.stem for p in themes_dir.glob("*.toml"))


def resolve_style(layers: list[dict], themes_dir: Path = DEFAULT_THEMES_DIR) -> dict:
    """The theme named by the last layer that says `theme`, with every layer on top."""
    name = next((layer["theme"] for layer in reversed(layers) if "theme" in layer), None)
    names = theme_names(themes_dir)
    if name not in names:
        raise StyleError(f"style.theme debe ser uno de: {', '.join(names) or f'ninguno en {themes_dir}'}")
    path = themes_dir / f"{name}.toml"
    try:
        style = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise StyleError(f"{path} no es TOML válido: {error}") from None
    for layer in layers:
        style = merge_style(style, {k: v for k, v in layer.items() if k != "theme"})
    return {"theme": name, **style}


def load_theme(name: str, themes_dir: Path = DEFAULT_THEMES_DIR) -> Theme:
    style = resolve_style([{"theme": name}], themes_dir)
    style.pop("theme")
    return parse_theme(style)
