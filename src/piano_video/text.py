"""On-screen text and ornament helpers."""

import math
from functools import lru_cache

from PIL import ImageDraw, ImageFont

FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
)


SERIF_PATHS = (
    "/usr/share/fonts/opentype/ebgaramond/EBGaramond12-Regular.otf",
    "/usr/share/fonts/truetype/ebgaramond/EBGaramond12-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
)


@lru_cache
def serif_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    return _load(SERIF_PATHS, size)


@lru_cache
def font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    return _load(FONT_PATHS, size)


def star_points(x: float, y: float, radius: float, points: int, inner: float) -> list[tuple[float, float]]:
    """Outline of a star pointing up; `inner` is the inner radius as a fraction."""
    outline = []
    for i in range(2 * points):
        reach = radius * (1 if i % 2 == 0 else inner)
        angle = i * math.pi / points - math.pi / 2
        outline.append((x + reach * math.cos(angle), y + reach * math.sin(angle)))
    return outline


def _load(paths: tuple[str, ...], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def draw_header(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    title: str,
    composer: str,
    color: tuple[int, int, int],
) -> None:
    """Title on the left and composer on the right, vertically centered."""
    margin = round(width * 0.03)
    middle = height / 2
    draw.text((margin, middle), title, font=font(round(height * 0.45)), fill=color, anchor="lm")
    draw.text(
        (width - margin, middle), composer, font=font(round(height * 0.3)), fill=color, anchor="rm"
    )
