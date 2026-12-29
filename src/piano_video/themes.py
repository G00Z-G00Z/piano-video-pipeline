"""Visual themes for the falling-notes renderer ([style] theme)."""

import colorsys
from dataclasses import dataclass

RGB = tuple[int, int, int]


def hsv(hue: float, saturation: float, value: float) -> RGB:
    red, green, blue = colorsys.hsv_to_rgb((hue % 360) / 360, saturation, value)
    return round(red * 255), round(green * 255), round(blue * 255)


@dataclass(frozen=True)
class Theme:
    background: tuple[RGB, RGB]  # top, bottom
    hands: dict[str, RGB]  # representative color of each hand
    # (hue at the low end, hue at the high end, low pitch, high pitch); None = flat color
    hue_ramps: dict[str, tuple[float, float, int, int]] | None = None
    glow_blur: int = 8
    glow_strength: float = 0.7
    spark_count: int = 10
    spark_life: float = 0.5
    effects: bool = False  # night sky, key halos, light beams, rings, glowing hit line

    def color(self, pitch: int, hand: str) -> RGB:
        if self.hue_ramps is None:
            return self.hands[hand]
        low_hue, high_hue, low, high = self.hue_ramps[hand]
        position = min(max((pitch - low) / (high - low), 0), 1)
        return hsv(low_hue + (high_hue - low_hue) * position, 0.82, 1.0)


THEMES = {
    "calm": Theme(
        background=((9, 11, 22), (27, 22, 44)),
        hands={"right": (64, 208, 214), "left": (255, 154, 108)},
    ),
    # Right hand: magenta -> red -> gold. Left hand: violet -> blue -> green.
    "vivid": Theme(
        background=((5, 4, 22), (32, 13, 62)),
        hands={"right": hsv(350, 0.82, 1.0), "left": hsv(205, 0.82, 1.0)},
        hue_ramps={"right": (305, 410, 62, 90), "left": (265, 145, 45, 67)},
        glow_blur=12,
        glow_strength=0.95,
        spark_count=24,
        spark_life=0.8,
        effects=True,
    ),
}
