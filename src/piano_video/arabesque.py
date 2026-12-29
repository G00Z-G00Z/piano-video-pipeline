"""Background of the "arabesque" decoration: a wide lattice of eight-point stars in
fine lines and a slim braided border under the top edge, all drawn here (no image
assets). It is meant to stay behind: notes, keys and cards come first.

Still shapes are drawn once; light drifts slowly across them at SKY_FPS.
"""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SKY_FPS = 15
LOW_W, LOW_H = 240, 135
SS = 2  # supersampling of the line art
CELL = 360  # lattice spacing in pixels at 1080p
BORDER_SPEED = 6  # pixels per second at 1080p
LINES, GOLD = (47, 214, 200), (242, 189, 85)  # turquoise and gold


def _circle(center, radius: float, angle: float):
    return center[0] + radius * np.cos(angle), center[1] + radius * np.sin(angle)


def _star(center, radius: float, points: int, inner: float, turn: float = 0.0) -> list:
    return [
        _circle(center, radius if i % 2 == 0 else radius * inner, turn + i * np.pi / points)
        for i in range(2 * points)
    ]


class ArabesqueSky:
    def __init__(self, width: int, height: int, floor: int, strength: float):
        """`floor` is the screen row where the background ends (top of the keyboard);
        `strength` (0 to 1) is how visible the ornament is."""
        self.width, self.height, self.floor = width, height, floor
        self.unit = height / 1080
        self.strength = strength
        self.lines = np.array(LINES, dtype=np.float32)
        self.gold = np.array(GOLD, dtype=np.float32)
        self.x = np.linspace(0, width / height, LOW_W, dtype=np.float32)[None, :]
        self.y = np.linspace(0, 1, LOW_H, dtype=np.float32)[:, None]
        self.lattice = self._lattice()
        self.border, self.period = self._border()
        self._light = lru_cache(maxsize=4)(self._light_layer)

    def _px(self, value: float) -> int:
        return max(1, round(value * self.unit))

    # line art

    def _lattice(self) -> Image.Image:
        """Grey mask of the star lattice with a soft glow."""
        cell = CELL * self.unit * SS
        image = Image.new("L", (self.width * SS, self.height * SS), 0)
        draw = ImageDraw.Draw(image)
        thin = self._px(2) * SS
        columns, rows = int(self.width * SS / cell) + 2, int(self.height * SS / cell) + 2
        left = (self.width * SS - cell * columns) / 2
        for row in range(rows + 1):
            for column in range(columns + 1):
                c = (left + column * cell, row * cell + cell * 0.1)
                # eight-point star (two squares' outline); its tips meet the neighbours'
                star = _star(c, cell / 2, 8, 0.765)
                draw.line([*star, star[0], star[1]], fill=255, width=thin, joint="curve")
        mask = image.resize((self.width, self.height), Image.LANCZOS)
        halo = mask.filter(ImageFilter.GaussianBlur(self._px(5)))
        return ImageChops.add(mask, halo)

    def _border(self) -> tuple[Image.Image, int]:
        """A braid of two fine vines with small buds; returns the strip and its period."""
        period = self._px(300)
        width, height = self.width + period, self._px(36)
        big = Image.new("RGBA", (width * SS, height * SS), (0, 0, 0, 0))
        draw = ImageDraw.Draw(big)
        middle, amplitude = height * SS / 2, self._px(10) * SS
        x = np.arange(0, width * SS, 4.0)
        wave = amplitude * np.sin(2 * np.pi * x / (period * SS))
        for sign, tint in ((1, GOLD), (-1, LINES)):
            points = list(zip(x, middle + sign * wave))
            draw.line(points, fill=(*tint, 255), width=self._px(1.6) * SS, joint="curve")
        half = period * SS / 2
        for n in range(int(width * SS / half) + 1):
            bud = _star((n * half + half / 2, middle), self._px(5) * SS, 4, 0.36)
            draw.polygon(bud, fill=(*(GOLD if n % 2 else LINES), 255))
        return big.resize((width, height), Image.LANCZOS), period

    # frames

    def bake(self, background: Image.Image) -> Image.Image:
        """Vignette plus the faint resting lattice."""
        x = np.linspace(-1, 1, self.width, dtype=np.float32)[None, :]
        y = np.linspace(-1, 1, self.height, dtype=np.float32)[:, None]
        shade = np.clip(1.15 - 0.42 * (x**2 * 0.8 + y**2), 0.4, 1.0)[..., None]
        pixels = np.asarray(background, dtype=np.float32) * shade
        line = np.asarray(self.lattice, dtype=np.float32)[..., None] / 255
        pixels += line * shade * self.lines * (0.13 * self.strength)
        return Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))

    def _light_layer(self, step: int) -> Image.Image:
        """Two soft pools of light wandering slowly along the lines."""
        t = step / SKY_FPS
        aspect = self.width / self.height
        field = np.zeros((LOW_H, LOW_W, 3), dtype=np.float32)
        for n, (tint, speed) in enumerate(((self.gold, 0.045), (self.lines, 0.033))):
            cx = aspect * (0.5 + 0.44 * np.sin(t * speed + n * 2.6))
            cy = 0.45 + 0.30 * np.cos(t * speed * 1.4 + n * 2.3)
            pool = np.exp(-(((self.x - cx) ** 2 + (self.y - cy) ** 2) / 0.36**2))
            field += pool[..., None] * tint * (0.28 * self.strength)
        light = Image.fromarray(np.clip(field, 0, 255).astype(np.uint8))
        light = light.resize((self.width, self.height), Image.BILINEAR)
        return ImageChops.multiply(light, Image.merge("RGB", (self.lattice,) * 3))

    def draw(self, image: Image.Image, t: float) -> Image.Image:
        image = ImageChops.add(image, self._light(int(t * SKY_FPS)))
        shift = round(t * BORDER_SPEED * self.unit) % self.period
        window = self.border.crop((shift, 0, shift + self.width, self.border.height))
        mask = window.getchannel("A").point(lambda a: round(a * 0.8 * self.strength))
        image.paste(window, (0, self._px(12)), mask)
        return image
