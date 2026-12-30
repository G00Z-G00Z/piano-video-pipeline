"""The options the pinned MIDIVisualizer (v7.3) reads from its config file.

The renderer ignores unknown keys and crashes on values of the wrong type, so
both are checked here. tests/test_checks.py compares this table with `--help`.
"""

import difflib
import math

from piano_video.domain.errors import ConfigError

_BOOLEAN = """
colors-per-set keyboard-custom-colors keyboard-highlight keyboard-minor-edges lock-colors loop
notes-major-img-scroll notes-minor-img-scroll pedal-img-mirrored pedal-merge bg-img-behind-keyboard
scroll-horizontal scroll-reverse show-bg-img show-blur show-blur-notes show-flashes show-horiz-lines
show-keyboard show-notes show-numbers show-particles show-pedal show-score show-vert-lines show-wave smooth
"""
_INTEGER = "flashes-img-columns flashes-img-rows particles-count sets-mode pedal-location"
_KEY = "min-key max-key sets-separator-key"
_NUMBER = """
bg-img-opacity bg-img-scroll-x bg-img-scroll-y blur-attenuation fadeout-notes flashes-halo-inner
flashes-halo-intensity flashes-halo-outer flashes-size keyboard-minor-height keyboard-size minor-size
notes-corner-radius notes-edge-intensity notes-edge-width notes-major-img-intensity notes-major-img-scale
notes-minor-img-intensity notes-minor-img-scale particles-expansion particles-size particles-speed
particles-turbulences pedal-img-offset-x pedal-img-offset-y pedal-opacity pedal-size preroll
score-digits-offset-x score-digits-offset-y score-digits-size score-lines-horizontal-width
score-lines-vertical-width scroll-speed time-scale wave-amplitude wave-frequency wave-noise-extent
wave-noise-intensity wave-opacity wave-size wave-speed
"""
_COLOR = """
color-bg color-bg-keyboard color-keyboard color-keyboard-major color-keyboard-minor color-lines
color-lines-horizontal color-lines-vertical color-numbers color-pedal color-pedal-center color-pedal-left
color-pedal-right color-pedal-top color-wave
"""
_TEXT = """
bg-img-path flashes-img-path notes-major-img-path notes-minor-img-path particles-paths
pedal-center-img-path pedal-side-img-paths pedal-top-img-path
"""
_LIST = "layers filter-hide-channels filter-hide-tracks filter-show-channels filter-show-tracks sets-separator-control-points"
_PER_SET = [
    f"color-{name}{suffix}"
    for name in ("major", "minor", "particles", "flashes")
    for suffix in ["", *(f"-{n}" for n in range(1, 12))]
]
QUALITIES = ("LOW_RES", "LOW", "MEDIUM", "HIGH", "HIGH_RES")

OPTIONS = {
    **{
        name: kind
        for kind, names in (
            ("boolean", _BOOLEAN), ("integer", _INTEGER), ("key", _KEY), ("number", _NUMBER),
            ("color", _COLOR), ("text", _TEXT), ("list", _LIST), ("quality", "quality"),
        )
        for name in names.split()
    },
    **dict.fromkeys(_PER_SET, "color"),
}


def _is_number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


_CHECKS = {
    "boolean": (lambda v: type(v) is bool or (type(v) is int and v in (0, 1)), "true o false"),
    "integer": (lambda v: type(v) is int, "un número entero"),
    "key": (lambda v: type(v) is int and 0 <= v <= 127, "una nota MIDI (0 a 127)"),
    "number": (_is_number, "un número"),
    "color": (
        lambda v: isinstance(v, list) and len(v) == 3 and all(map(_is_number, v)),
        "una lista de tres números [R, G, B] entre 0 y 1",
    ),
    "text": (lambda v: isinstance(v, str) and bool(v.strip()) and v.isprintable(), "un texto de una línea, no vacío"),
    "list": (lambda v: isinstance(v, list) and bool(v) and all(map(_is_number, v)), "una lista de números"),
    "quality": (lambda v: v in QUALITIES, f"uno de {', '.join(QUALITIES)}"),
}


def check_option(key: str, value) -> None:
    name = f"style.visualizer.{key}"
    if key not in OPTIONS:
        close = difflib.get_close_matches(key, OPTIONS, n=1)
        hint = f" (¿quisiste decir {close[0]}?)" if close else ""
        raise ConfigError(f"{name}: MIDIVisualizer no tiene esa opción{hint}")
    accepts, expected = _CHECKS[OPTIONS[key]]
    if not accepts(value):
        raise ConfigError(f"{name} debe ser {expected}; llegó {value!r}")
