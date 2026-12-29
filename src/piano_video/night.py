"""Mystical night sky for the vivid theme: moon, nebula, aurora, light shafts, mist.

The moving light is computed small in numpy and scaled up, which is cheap and
naturally soft; stars and motes are drawn at full size.
"""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

LOW_W, LOW_H = 480, 270
SKY_FPS = 15  # the light is soft and drifts slowly: one sky per four video frames is enough
MOON = (0.845, 0.175)  # fraction of width and height
STAR_COUNT, MOTE_COUNT = 170, 46


def _noise(rng: np.random.Generator, cells_x: int, cells_y: int, octaves: int = 4) -> np.ndarray:
    """Smooth fractal noise in 0..1 that wraps horizontally, so it can drift forever."""
    total, weight = np.zeros((LOW_H, LOW_W)), 0.0
    for octave in range(octaves):
        gx, gy, amount = cells_x * 2**octave, cells_y * 2**octave, 0.55**octave
        grid = rng.uniform(0, 1, (gy + 1, gx))
        x = np.arange(LOW_W) * gx / LOW_W
        y = np.arange(LOW_H) * gy / LOW_H
        xi, yi = x.astype(int), y.astype(int)
        fx, fy = x - xi, (y - yi)[:, None]
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        top = grid[yi][:, xi] * (1 - fx) + grid[yi][:, (xi + 1) % gx] * fx
        bottom = grid[yi + 1][:, xi] * (1 - fx) + grid[yi + 1][:, (xi + 1) % gx] * fx
        total += (top * (1 - fy) + bottom * fy) * amount
        weight += amount
    field = total / weight
    return ((field - field.min()) / (field.max() - field.min())).astype(np.float32)


def _drift(field: np.ndarray, shift: float) -> np.ndarray:
    """Horizontal scroll by a fractional number of pixels (no stepping)."""
    whole = int(np.floor(shift))
    part = np.float32(shift - whole)
    return np.roll(field, whole, axis=1) * (1 - part) + np.roll(field, whole + 1, axis=1) * part


def _color(r: float, g: float, b: float) -> np.ndarray:
    return np.array((r, g, b), dtype=np.float32)


class NightSky:
    def __init__(self, width: int, height: int, floor: int, strength: float = 1.0):
        """`floor` is the screen row where the sky ends (top of the keyboard);
        `strength` (0 to 1) is how visible the sky's light and particles are."""
        self.strength = strength
        self.width, self.height, self.floor = width, height, floor
        self.unit = height / 1080
        rng = np.random.default_rng(11)
        self.x = np.linspace(0, 1, LOW_W, dtype=np.float32)[None, :]
        self.y = np.linspace(0, 1, LOW_H, dtype=np.float32)[:, None]
        self.violet = np.clip(_noise(rng, 5, 3, 5) - 0.42, 0, None) * 1.9
        self.blue = np.clip(_noise(rng, 4, 3, 5) - 0.45, 0, None) * 1.9
        self.mist = _noise(rng, 6, 9, 4)
        self.rays = _noise(rng, 24, 2, 2)[0]  # one row: vertical striations
        # nebula clouds gather along a diagonal band
        self.band = np.exp(-(((self.y - 0.62 + 0.42 * self.x) / 0.34) ** 2)) * 0.8 + 0.2
        edge = ((self.x - 0.5) / 0.72) ** 2 + ((self.y - 0.45) / 0.78) ** 2
        self.vignette = np.clip(1.12 - 0.55 * edge, 0.35, 1.0)[..., None].astype(np.float32)
        self.stars = rng.uniform(0, 1, (STAR_COUNT, 4))
        self.motes = rng.uniform(0, 1, (MOTE_COUNT, 4))
        self._mote = lru_cache(maxsize=None)(self._mote_sprite)
        self._light = lru_cache(maxsize=4)(self._light_layer)

    def bake(self, background: Image.Image) -> Image.Image:
        """Add the parts that never move to the gradient: vignette and moon."""
        shade = Image.fromarray((self.vignette[..., 0] * 255).astype(np.uint8))
        shade = shade.resize(background.size, Image.BILINEAR)
        image = ImageChops.multiply(background, Image.merge("RGB", (shade, shade, shade)))
        return ImageChops.screen(image, self._moon().point(lambda v: round(v * self.strength)))

    def _moon(self) -> Image.Image:
        unit = self.unit
        cx, cy, radius = MOON[0] * self.width, MOON[1] * self.height, 52 * unit
        x = np.arange(self.width, dtype=np.float32) - cx
        y = np.arange(self.height, dtype=np.float32)[:, None] - cy
        distance = np.sqrt(x**2 + y**2)
        outside = np.clip(distance - radius, 0, None)
        halo = np.exp(-outside / (34 * unit))[..., None] * _color(64, 54, 108)
        halo += np.exp(-outside / (190 * unit))[..., None] * _color(26, 20, 52)
        ring = np.exp(-(((distance - radius * 3.1) / (7 * unit)) ** 2))
        halo += ring[..., None] * _color(9, 8, 17)
        # a pale disc with a soft shaded side and a few faint seas
        disc = np.clip(radius - distance + 0.5, 0, 1)
        side = np.sqrt((x - radius * 0.55) ** 2 + (y + radius * 0.3) ** 2) / (radius * 1.9)
        surface = np.clip(1.0 - 0.55 * side**2, 0.45, 1.0)
        for sx, sy, size, depth in ((-0.3, -0.2, 0.34, 0.16), (0.25, 0.3, 0.26, 0.13), (-0.1, 0.45, 0.18, 0.1)):
            spot = (x - sx * radius) ** 2 + (y - sy * radius) ** 2
            surface = surface * (1 - depth * np.exp(-spot / (size * radius) ** 2))
        face = surface[..., None] * _color(196, 192, 222)
        light = halo * (1 - disc[..., None]) + face * disc[..., None]
        return Image.fromarray(np.clip(light, 0, 255).astype(np.uint8))

    def _light_layer(self, step: int) -> Image.Image:
        """The moving light at video time step / SKY_FPS, at full size."""
        t = step / SKY_FPS
        x, y = self.x, self.y

        light = (_drift(self.violet, t * 2.6) * self.band)[..., None] * _color(92, 30, 128)
        light += (_drift(self.blue, -t * 1.9) * self.band)[..., None] * _color(14, 62, 118)

        # two aurora curtains: a soft lower edge and a long tail upward
        for base, speed, phase, color in (
            (0.34, 0.21, 0.0, _color(20, 112, 104)),
            (0.20, 0.16, 2.4, _color(82, 40, 140)),
        ):
            edge = base + 0.065 * np.sin(x * 6.0 + t * speed + phase) + 0.035 * np.sin(x * 14.0 - t * speed * 1.7)
            offset = y - edge
            curtain = np.where(offset < 0, np.exp(offset / 0.13), np.exp(-((offset / 0.028) ** 2)))
            stripes = np.interp(
                (x[0] * LOW_W + t * 5 * (1 if phase else -1)) % LOW_W, np.arange(LOW_W), self.rays, period=LOW_W
            ).astype(np.float32)
            light += (curtain * (0.3 + 0.7 * stripes[None, :]))[..., None] * color

        # light shafts falling from the moon, slowly swaying
        dx, dy = (x - MOON[0]) * LOW_W / LOW_H, y - MOON[1]
        angle = np.arctan2(dx, np.maximum(dy, 1e-3))
        shafts = np.zeros_like(angle)
        for n, (center, spread) in enumerate(((-0.95, 0.07), (-0.62, 0.045), (-0.30, 0.085), (0.12, 0.05))):
            sway = 0.05 * np.sin(t * 0.17 + n * 1.9)
            strength = 0.65 + 0.35 * np.sin(t * 0.31 + n * 2.6)
            shafts += np.exp(-(((angle - center - sway) / spread) ** 2)) * np.float32(strength)
        reach = np.clip(dy * 5, 0, 1) * np.exp(-np.sqrt(dx**2 + dy**2) / 0.85)
        light += (shafts * reach)[..., None] * _color(92, 84, 150)

        # mist lying over the keyboard
        floor = self.floor / self.height
        low = np.exp(-(((y - floor) / 0.14) ** 2))
        body = 0.25 + 0.75 * _drift(self.mist, t * 5.5) * _drift(self.mist[::-1], -t * 3.5) * 1.8
        light += (low * body)[..., None] * _color(72, 54, 120)

        light *= self.vignette * (0.82 * self.strength)  # keep notes and cards readable
        # leave the moon's face clear of clouds and shafts
        light *= np.clip(np.sqrt((dx * LOW_H) ** 2 + (dy * LOW_H) ** 2) / 34 - 0.4, 0.12, 1)[..., None]
        image = Image.fromarray(np.clip(light, 0, 255).astype(np.uint8))
        return image.resize((self.width, self.height), Image.BILINEAR)

    def draw(self, image: Image.Image, t: float) -> Image.Image:
        image = ImageChops.add(image, self._light(int(t * SKY_FPS)))
        self._draw_stars(image, t)
        self._draw_motes(image, t)
        return image

    def _draw_stars(self, image: Image.Image, t: float) -> None:
        draw = ImageDraw.Draw(image)
        moon = (MOON[0] * self.width, MOON[1] * self.height)
        for n, (sx, sy, size, phase) in enumerate(self.stars):
            px = (sx * self.width + t * (1.0 + 2.0 * size) * self.unit) % self.width
            py = sy * self.floor * 0.94
            if (px - moon[0]) ** 2 + (py - moon[1]) ** 2 < (75 * self.unit) ** 2:
                continue
            twinkle = 0.5 + 0.5 * np.sin(t * (0.7 + 1.8 * phase) + phase * 40)
            level = (55 + (70 + 120 * size**2) * twinkle) * self.strength
            color = (round(level * 0.92), round(level * 0.9), round(min(255, level * 1.12)))
            radius = (0.6 + 1.3 * size**2) * self.unit
            draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill=color)
            if n % 17 == 0 and twinkle > 0.55:  # a few bright stars flare into a cross
                arm = (3 + 12 * (twinkle - 0.55)) * self.unit
                faint = tuple(round(c * 0.6) for c in color)
                draw.line((px - arm, py, px + arm, py), fill=faint)
                draw.line((px, py - arm, px, py + arm), fill=faint)

    def _mote_sprite(self, size: int, level: int) -> Image.Image:
        dot = Image.new("L", (size * 3, size * 3), 0)
        ImageDraw.Draw(dot).ellipse((size, size, size * 2, size * 2), fill=255)
        alpha = dot.filter(ImageFilter.GaussianBlur(size * 0.45)).point(lambda a: round(a * level / 10))
        sprite = Image.new("RGBA", dot.size, (196, 176, 255, 0))
        sprite.putalpha(alpha)
        return sprite

    def _draw_motes(self, image: Image.Image, t: float) -> None:
        """Glowing dust rising slowly with a gentle sway."""
        for mx, my, size, phase in self.motes:
            rise = (my - t * (0.010 + 0.018 * size)) % 1
            px = mx * self.width + 26 * self.unit * np.sin(t * (0.3 + 0.4 * phase) + phase * 20)
            py = rise * self.floor
            pulse = 0.6 + 0.4 * np.sin(t * (0.8 + phase) + phase * 9)
            level = round(min(1.0, rise / 0.15, (1 - rise) / 0.05) * pulse * 8 * self.strength)
            if level < 1:
                continue
            sprite = self._mote(max(3, round((4 + 7 * size) * self.unit)), level)
            image.paste(sprite, (round(px) - sprite.width // 2, round(py) - sprite.height // 2), sprite)
