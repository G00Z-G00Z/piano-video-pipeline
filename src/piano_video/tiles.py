"""Falling-notes ("tiles") renderer: an 88-key keyboard with notes falling onto it.

Sprites (tiles, lit keys, glows) are drawn once with Pillow and pasted per frame,
which keeps 1080p60 renders fast.
"""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from piano_video.arabesque import ArabesqueSky
from piano_video.audio import Note
from piano_video.narration import (
    CARD_MARGIN, CARD_WIDTH, MIN_CARD_WIDTH, Card, card_image, free_widths, opacity,
)
from piano_video.night import NightSky
from piano_video.text import font, serif_font, star_points
from piano_video.themes import Theme, hsv

LOWEST, HIGHEST = 21, 108  # A0 .. C8
BLACK_PITCH_CLASSES = {1, 3, 6, 8, 10}

WHITE = (255, 255, 255)
SPARK_TINT = (255, 215, 90)
HALO_ABOVE = 210  # pixels at 1080p that a lit key's halo rises above the keyboard
AFTERGLOW = 0.22  # decay time of a released key, in seconds
AFTERGLOW_LIFE = 0.7


@dataclass(frozen=True)
class Key:
    x0: float
    x1: float
    black: bool


def split_hands(pitches: Sequence[int], split: int = 60) -> list[str]:
    """Guess the hand by pitch: below `split` (middle C) is the left hand."""
    return ["left" if pitch < split else "right" for pitch in pitches]


def assign_hands(notes: Sequence[Note], known: Mapping[str, str]) -> list[str]:
    """Hand from the score match when there is one, otherwise from the pitch."""
    guessed = split_hands([n.pitch for n in notes])
    return [known.get(note.id, hand) for note, hand in zip(notes, guessed)]


def visual_ends(notes: Sequence[Note], gap: float = 0.06, minimum: float = 0.12) -> list[float]:
    """When each tile and lit key ends: short notes stay visible and a repeated
    pitch is released `gap` seconds before it is struck again."""
    ends = [n.onset + max(n.duration, minimum) for n in notes]
    following: dict[int, float] = {}
    for i in sorted(range(len(notes)), key=lambda i: notes[i].onset, reverse=True):
        note = notes[i]
        if note.pitch in following:
            ends[i] = min(ends[i], max(following[note.pitch] - gap, note.onset + gap / 2))
        following[note.pitch] = note.onset
    return [round(end, 6) for end in ends]


def _keyboard_height(height: int) -> int:
    return round(height * 0.17)


def _pixels_per_frame(height: int, fps: int) -> int:
    # a whole number, so the fall is perfectly even
    return max(1, round((height - _keyboard_height(height)) / 3.3 / fps))


def fall_seconds(height: int, fps: int) -> float:
    """How long a tile takes from the top of the screen to the keyboard."""
    return (height - _keyboard_height(height)) / (_pixels_per_frame(height, fps) * fps)


def key_layout(width: int) -> dict[int, Key]:
    """Horizontal position of every key, with white keys filling the width."""
    whites = [p for p in range(LOWEST, HIGHEST + 1) if p % 12 not in BLACK_PITCH_CLASSES]
    white_w = width / len(whites)
    black_w = white_w * 0.6
    keys: dict[int, Key] = {}
    index = 0
    for pitch in range(LOWEST, HIGHEST + 1):
        if pitch % 12 in BLACK_PITCH_CLASSES:
            center = index * white_w  # boundary between the previous and next white key
            keys[pitch] = Key(center - black_w / 2, center + black_w / 2, True)
        else:
            keys[pitch] = Key(index * white_w, (index + 1) * white_w, False)
            index += 1
    return keys


def _mix(a, b, amount: float) -> tuple[int, ...]:
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def _gradient(width: int, height: int, top, bottom) -> Image.Image:
    ramp = np.linspace(0, 1, height)[:, None]
    column = np.asarray(top) * (1 - ramp) + np.asarray(bottom) * ramp
    noise = np.random.default_rng(0).uniform(-0.5, 0.5, (height, width, 1))  # avoids banding
    return Image.fromarray(np.clip(column[:, None, :] + noise + 0.5, 0, 255).astype(np.uint8))


def _picture(path, width: int, height: int, dim: float) -> Image.Image:
    """A picture cropped to fill the frame and darkened."""
    try:
        with Image.open(path) as source:
            picture = source.convert("RGB")
    except OSError as error:
        raise ValueError(f"no se pudo leer la imagen de fondo {path}: {error}") from None
    picture = ImageOps.fit(picture, (width, height), Image.LANCZOS)
    return picture.point(lambda v: round(v * (1 - dim)))


def _radial(width: int, height: int, strength: float) -> Image.Image:
    """Soft elliptical alpha mask."""
    y, x = np.mgrid[-1 : 1 : height * 1j, -1 : 1 : width * 1j]
    alpha = np.clip(1 - np.sqrt(x**2 + y**2), 0, 1) ** 1.8
    return Image.fromarray((alpha * strength * 255).astype(np.uint8))


def _fade(t: float, start: float, end: float, ramp: float = 0.8) -> float:
    return float(np.clip(min((t - start) / ramp, (end - t) / ramp), 0, 1))


class TilesRenderer:
    def __init__(
        self,
        notes: Sequence[Note],
        width: int,
        height: int,
        title: str,
        composer: str,
        hands: Sequence[str] | None = None,
        beats: Sequence[float] = (),
        fps: int = 60,
        duration: float | None = None,
        *,
        theme: Theme,
        cards: Sequence[Card] = (),
        pianist: str = "",
        intro: float = 0.0,
    ):
        """`intro` seconds of opening title card (0 = only the title over the first
        notes); `pianist` is credited there, at the end and, after an intro, in a corner."""
        self.notes = list(notes)
        self.theme = theme
        self.ornament = theme.decoration == "arabesque"
        self.hands = list(hands) if hands else split_hands([n.pitch for n in self.notes])
        self.ends = visual_ends(self.notes)
        self.width, self.height, self.fps = width, height, fps
        self.duration = duration or max(self.ends) + 2.0
        self.beats = list(beats)
        self.unit = height / 1080
        self.keys = key_layout(width)
        self.keyboard_h = _keyboard_height(height)
        self.keyboard_top = height - self.keyboard_h
        self.step = _pixels_per_frame(height, fps)
        self.pixels_per_second = self.step * fps
        self.lookahead = fall_seconds(height, fps)
        self.glow_pad = self._px(self.theme.glow_size * 2.5)
        self.sky = None
        if theme.decoration != "none":
            sky = ArabesqueSky if self.ornament else NightSky
            self.sky = sky(width, height, self.keyboard_top, theme.decoration_strength)
        self.background = self._background()
        self.keyboard = self._keyboard()
        self.pianist, self.intro = pianist, intro
        self.header = self._header(title, composer)
        self.title_card = self._title_card(title, composer) if intro else None
        self._lit = lru_cache(maxsize=None)(self._lit_key)
        self._tile = lru_cache(maxsize=None)(self._tile_sprite)
        self._bloom = lru_cache(maxsize=None)(self._bloom_sprite)
        self._spark = lru_cache(maxsize=None)(self._spark_sprite)
        self._beam = lru_cache(maxsize=None)(self._beam_sprite)
        self._ring = lru_cache(maxsize=None)(self._ring_sprite)
        self._halo = lru_cache(maxsize=None)(self._halo_sprite)
        self.cards = self._cards(cards)
        self.credit = self._credit(title, composer) if intro and pianist else None
        line = theme.hit_line
        self.glowing_line = line == "rainbow" or (line != "off" and theme.key_halo)
        if self.glowing_line:
            self.hit_line = self._hit_line()

    def _cards(self, cards: Sequence[Card]) -> list[tuple[Card, Image.Image, int]]:
        """Card images and their column, placed beside every key the piece plays."""
        if not cards:
            return []
        free = dict(zip(("left", "right"), free_widths([n.pitch for n in self.notes if n.pitch in self.keys], self.width)))
        margin = self._px(CARD_MARGIN)
        accents = (self.theme.hands["left"].accent, self.theme.hands["right"].accent)
        placed = []
        for card in cards:
            width = min(self._px(CARD_WIDTH), int(free[card.side]) - 2 * margin)
            if width < self._px(MIN_CARD_WIDTH):
                raise ValueError(f"no hay espacio para tarjetas en el lado {card.side!r}: usa el otro lado")
            x = margin if card.side == "left" else self.width - margin - width
            placed.append((card, card_image(card, width, self.unit, accents, self.ornament), x))
        return placed

    def _px(self, value: float) -> int:
        return max(1, round(value * self.unit))

    # static layers

    def _background(self) -> Image.Image:
        if self.theme.image:
            image = _picture(self.theme.image, self.width, self.height, self.theme.dim).convert("RGBA")
        else:
            image = _gradient(self.width, self.height, *self.theme.background).convert("RGBA")
        lines = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(lines)
        for pitch, key in self.keys.items():
            if pitch % 12 in (0, 5):  # octave line at C, a fainter one at F
                alpha = 30 if pitch % 12 == 0 else 12
                x = round(key.x0)
                draw.line((x, 0, x, self.keyboard_top), fill=(190, 200, 255, alpha), width=self._px(1.5))
        image.alpha_composite(lines)
        image = image.convert("RGB")
        return self.sky.bake(image) if self.sky else image

    def _keyboard(self) -> Image.Image:
        width, height = self.width, self.keyboard_h
        keys = Image.new("RGB", (width, height), (6, 6, 10))
        # the vivid keyboard is dimmed to moonlight so lit keys can shine
        shades = ((112, 108, 146), (172, 168, 204)) if self.theme.key_halo else ((206, 208, 216), (248, 248, 250))
        if self.ornament:
            shades = ((141, 138, 128), (217, 210, 189))  # old ivory
        face = _gradient(width, height, *shades)
        white_mask = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(white_mask)
        for key in self.keys.values():
            if not key.black:
                draw.rounded_rectangle(
                    (round(key.x0) + 1, -10, round(key.x1) - 1, height - self._px(4)),
                    radius=self._px(5), fill=255,
                )
        keys.paste(face, (0, 0), white_mask)
        draw = ImageDraw.Draw(keys)
        for key in self.keys.values():
            if key.black:
                x0, x1, bottom = round(key.x0), round(key.x1), self._black_height()
                draw.rounded_rectangle((x0, -10, x1, bottom), radius=self._px(4), fill=(14, 14, 20))
                draw.rounded_rectangle(
                    (x0 + self._px(4), 0, x1 - self._px(4), bottom - self._px(10)),
                    radius=self._px(3), fill=(34, 35, 46),
                )
        shade = Image.new("L", (1, self._px(14)))
        shade.putdata([round(150 * (1 - i / shade.height)) for i in range(shade.height)])
        keys.paste((0, 0, 0), (0, 0, width, shade.height), shade.resize((width, shade.height)))
        return keys

    def _black_height(self) -> int:
        return round(self.keyboard_h * 0.62)

    def _header(self, title: str, composer: str) -> Image.Image:
        if self.ornament:
            return self._ornate_header(title, composer)
        width, height = self.width, round(self.height * 0.24)
        layer = Image.new("RGBA", (width, height), (*self.theme.background[0], 0))
        scrim = Image.new("L", (1, height))
        strength = 205 if self.theme.key_halo else 232
        scrim.putdata([round(strength * (1 - (i / height) ** 4)) for i in range(height)])
        layer.putalpha(scrim.resize((width, height)))
        draw = ImageDraw.Draw(layer)
        draw.text(
            (width / 2, height * 0.32), title, font=serif_font(self._px(76)),
            fill=(244, 240, 232, 255), anchor="mm",
        )
        rule_y, half = round(height * 0.52), self._px(60)
        draw.line(
            (width / 2 - half, rule_y, width / 2 + half, rule_y),
            fill=(*_mix(self.theme.hands["left"].accent, self.theme.hands["right"].accent, 0.5), 190), width=self._px(2),
        )
        spacing, name = self._px(6), composer.upper()
        small = font(self._px(24))
        total = sum(draw.textlength(c, font=small) + spacing for c in name) - spacing
        x = (width - total) / 2
        for char in name:
            draw.text((x, height * 0.66), char, font=small, fill=(178, 182, 204, 255), anchor="lm")
            x += draw.textlength(char, font=small) + spacing
        self._pianist_line(draw, width / 2, height * 0.86, (222, 224, 240, 255))
        return layer

    def _pianist_line(self, draw: ImageDraw.ImageDraw, x: float, y: float, color) -> None:
        if self.pianist:
            draw.text((x, y), f"Piano: {self.pianist}", font=serif_font(self._px(30)), fill=color, anchor="mm")

    def _ornate_header(self, title: str, composer: str) -> Image.Image:
        """Ivory title over a gold rule with an eight-point star, spaced gold composer."""
        width, height = self.width, round(self.height * 0.24)
        ivory, gold = (248, 240, 216, 255), (224, 180, 88, 255)
        scrim = Image.new("L", (1, height))
        scrim.putdata([round(216 * (1 - (i / height) ** 4)) for i in range(height)])
        layer = Image.new("RGBA", (width, height), (4, 11, 38, 0))
        layer.putalpha(scrim.resize((width, height)))
        ink = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(ink)
        draw.text((width / 2, height * 0.32), title, font=serif_font(self._px(80)), fill=ivory, anchor="mm")
        rule_y, gap, half = round(height * 0.52), self._px(22), self._px(150)
        for side in (-1, 1):
            draw.line(
                (width / 2 + side * gap, rule_y, width / 2 + side * half, rule_y), fill=gold, width=self._px(2)
            )
            end = width / 2 + side * (half + self._px(8))
            draw.polygon(star_points(end, rule_y, self._px(6), 4, 0.4), fill=gold)
        draw.polygon(star_points(width / 2, rule_y, self._px(14), 8, 0.6), fill=gold)
        spacing, name = self._px(6), composer.upper()
        small = serif_font(self._px(28))
        total = sum(draw.textlength(c, font=small) + spacing for c in name) - spacing
        x = (width - total) / 2
        for char in name:
            draw.text((x, height * 0.67), char, font=small, fill=(230, 196, 116, 255), anchor="lm")
            x += draw.textlength(char, font=small) + spacing
        self._pianist_line(draw, width / 2, height * 0.86, ivory)
        layer.alpha_composite(ink)
        return layer

    # credits

    def _inks(self):
        """Title, secondary and rule colors of the theme, and its darkest color."""
        if self.ornament:
            return (248, 240, 216), (230, 196, 116), (224, 180, 88), (4, 11, 38)
        left, right = self.theme.hands["left"].accent, self.theme.hands["right"].accent
        return (244, 240, 232), (190, 194, 214), _mix(left, right, 0.5), self.theme.background[0]

    def _fitted(self, draw: ImageDraw.ImageDraw, text: str, size: int, width: float):
        """The serif font at `size` (1080p pixels), smaller if the text needs it."""
        face = serif_font(self._px(size))
        length = draw.textlength(text, font=face)
        return face if length <= width else serif_font(max(1, int(self._px(size) * width / length)))

    def _title_card(self, title: str, composer: str) -> Image.Image:
        """Full-screen opening: title, composer and who plays."""
        ink, secondary, rule, dark = self._inks()
        width, height = self.width, self.height
        layer = Image.new("RGBA", (width, height), (*dark, 0))
        # darkest behind the text, so the background still shows around it
        y = np.linspace(-1, 1, height)[:, None]
        x = np.linspace(-1, 1, width)[None, :]
        shade = np.clip(1.25 - np.sqrt((x / 0.95) ** 2 + (y / 0.9) ** 2), 0, 1)
        layer.putalpha(Image.fromarray((90 + 140 * shade).astype(np.uint8)))
        words = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(words)
        room, middle = width * 0.9, width / 2
        draw.text(
            (middle, height * 0.36), title, font=self._fitted(draw, title, 150, room), fill=(*ink, 255), anchor="mm"
        )
        rule_y, gap, half = round(height * 0.475), self._px(30), self._px(230)
        for side in (-1, 1):
            draw.line((middle + side * gap, rule_y, middle + side * half, rule_y), fill=(*rule, 255), width=self._px(2))
        if self.ornament:
            draw.polygon(star_points(middle, rule_y, self._px(18), 8, 0.6), fill=(*rule, 255))
        else:
            draw.polygon(star_points(middle, rule_y, self._px(10), 4, 0.5), fill=(*rule, 255))
        draw.text(
            (middle, height * 0.56), composer, font=self._fitted(draw, composer, 58, room),
            fill=(*secondary, 255), anchor="mm",
        )
        if self.pianist:
            line = f"Piano: {self.pianist}"
            draw.text(
                (middle, height * 0.67), line, font=self._fitted(draw, line, 46, room), fill=(*ink, 255), anchor="mm"
            )
        layer.alpha_composite(words)
        return layer

    def _credit(self, title: str, composer: str) -> tuple[Image.Image, int, int] | None:
        """Small "title · composer / Piano: name" in a top corner beside every key
        the piece plays, so it never covers a note; cards sit lower, at mid height."""
        pitches = [n.pitch for n in self.notes if n.pitch in self.keys]
        free = free_widths(pitches, self.width)
        side = 0 if free[0] >= free[1] else 1
        margin = self._px(CARD_MARGIN)
        room = free[side] - 2 * margin
        ink, secondary, _, _ = self._inks()
        lines = ((f"{title} · {composer}", ink), (f"Piano: {self.pianist}", secondary))
        probe = ImageDraw.Draw(Image.new("L", (1, 1)))
        longest = max(probe.textlength(text, font=serif_font(self._px(28))) for text, _ in lines)
        size = int(self._px(28) * min(1.0, room / longest)) if longest else 0
        if size < self._px(17):
            return None
        face, line_h, pad = serif_font(size), round(size * 1.3), self._px(6)
        width = int(max(probe.textlength(text, font=face) for text, _ in lines)) + 2 * pad
        image = Image.new("RGBA", (width, 2 * line_h + 2 * pad), (0, 0, 0, 0))
        shadow = Image.new("L", image.size, 0)
        anchor, x = ("la", pad) if side == 0 else ("ra", width - pad)
        for row, (text, _) in enumerate(lines):
            ImageDraw.Draw(shadow).text((x, pad + row * line_h), text, font=face, fill=220, anchor=anchor)
        image.paste((0, 0, 0, 255), (0, 0), shadow.filter(ImageFilter.GaussianBlur(self._px(3))))
        words = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(words)
        for row, (text, color) in enumerate(lines):
            draw.text((x, pad + row * line_h), text, font=face, fill=(*color, 225), anchor=anchor)
        image.alpha_composite(words)
        left = margin - pad if side == 0 else self.width - margin - width + pad
        return image, left, self._px(58)

    # sprites

    def _tile_sprite(self, width: int, height: int, color, black: bool) -> Image.Image:
        if black:
            color = _mix(color, (20, 16, 50), 0.28)
        pad, s = self.glow_pad, 3  # supersampling
        size = (width + 2 * pad, height + 2 * pad)
        box = (pad * s, pad * s, (pad + width) * s - 1, (pad + height) * s - 1)
        radius = min(self._px(9), width // 2, height // 2) * s

        mask = Image.new("L", (size[0] * s, size[1] * s), 0)
        ImageDraw.Draw(mask).rounded_rectangle(box, radius=radius, fill=255)
        mask = mask.resize(size, Image.LANCZOS)

        glow = mask.filter(ImageFilter.GaussianBlur(self._px(self.theme.glow_size)))
        sprite = Image.new("RGBA", size, (*color, 0))
        sprite.putalpha(glow.point(lambda a: round(a * self.theme.glow)))

        body = Image.new("RGBA", size, (*color, 0))
        ramp = _gradient(size[0], height, _mix(color, (30, 20, 70), 0.35), _mix(color, WHITE, 0.18))
        body.paste(ramp, (0, pad))
        draw = ImageDraw.Draw(body)
        inner = (pad + width * 0.16, pad + self._px(4), pad + width * 0.34, pad + height - self._px(5))
        if inner[3] > inner[1] and inner[2] > inner[0]:
            draw.rounded_rectangle(inner, radius=self._px(3), fill=_mix(color, WHITE, 0.32))
        cap = min(self._px(5), height // 3)
        draw.rectangle((0, pad + height - cap, size[0], pad + height), fill=_mix(color, WHITE, 0.7))
        body.putalpha(mask)
        sprite.alpha_composite(body)
        if self.theme.key_halo:  # bright neon rim
            rim = ImageDraw.Draw(sprite)
            rim.rounded_rectangle(
                (pad, pad, pad + width - 1, pad + height - 1), radius=radius // s,
                outline=(*_mix(color, WHITE, 0.6), 255), width=self._px(2),
            )
        return sprite

    def _lit_key(self, pitch: int, color) -> tuple[Image.Image, int]:
        key = self.keys[pitch]
        x0 = round(key.x0) + (0 if key.black else 1)
        width = max(1, round(key.x1) - (0 if key.black else 1) - x0 + 1)
        height = self._black_height() + 1 if key.black else self.keyboard_h - self._px(4) + 1
        ramp = _gradient(width, height, _mix(color, WHITE, 0.55), color).convert("RGBA")
        if self.theme.key_halo:
            ramp = self._shine(width, height, color)
        mask = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle((0, -10, width - 1, height - 1), radius=self._px(5), fill=255)
        if not key.black:  # keep the neighbouring black keys on top
            for other in self.keys.values():
                if other.black and other.x1 > key.x0 and other.x0 < key.x1:
                    draw.rounded_rectangle(
                        (round(other.x0) - x0, -10, round(other.x1) - x0, self._black_height()),
                        radius=self._px(4), fill=0,
                    )
        ramp.putalpha(mask)
        return ramp, x0

    def _shine(self, width: int, height: int, color) -> Image.Image:
        """Surface of a lit key: white-hot core, saturated rim and a glossy streak."""
        x = np.linspace(-1, 1, width)[None, :]
        y = np.linspace(0, 1, height)[:, None]
        core = np.exp(-((x / 0.75) ** 2 + ((y - 0.62) / 0.42) ** 2))
        gloss = np.exp(-(((x + 0.52) / 0.14) ** 2)) * np.clip(np.sin(np.pi * np.clip(y * 1.05, 0, 1)), 0, 1)
        lip = np.exp(-(((y - 0.93) / 0.035) ** 2)) * np.ones_like(x)
        white = np.clip(0.92 * core + 0.75 * gloss + 0.7 * lip, 0, 1)[..., None]
        rgb = np.array(color) * (1 - white) + 255 * white
        return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")

    def _halo_sprite(self, pitch: int, color, level: int) -> tuple[Image.Image, int, int]:
        """Light around a struck key, to be screened over the keys and the sky.
        Returns the RGB sprite and its position."""
        key = self.keys[pitch]
        center = (key.x0 + key.x1) / 2
        half, above = self._px(200), self._px(HALO_ABOVE)
        length = self._black_height() if key.black else self.keyboard_h
        x0, y0 = round(center) - half, self.keyboard_top - above
        size = (2 * half, above + self.keyboard_h)

        shape = Image.new("L", size, 0)
        ImageDraw.Draw(shape).rounded_rectangle(
            (round(key.x0) - x0, above, round(key.x1) - x0, above + length), radius=self._px(6), fill=255
        )
        aura = np.asarray(shape.filter(ImageFilter.GaussianBlur(self._px(13))), dtype=np.float64) / 255

        dx = np.arange(size[0])[None, :] - (center - x0)
        dy = np.arange(size[1])[:, None] - (above + self._px(18))
        wide = np.exp(-((dx / self._px(96)) ** 2 + (dy / np.where(dy < 0, self._px(105), self._px(125))) ** 2))
        hot = np.exp(-((dx / self._px(30)) ** 2 + (dy / self._px(24)) ** 2))
        # fade to nothing at the sprite's border so no rectangle shows
        edge = np.clip((half - np.abs(dx)) / self._px(50), 0, 1) * np.clip((dy + above) / self._px(60), 0, 1)
        tinted = (np.clip(0.9 * aura + 0.8 * wide, 0, 1) * edge)[..., None] * np.array(color)
        light = tinted + (0.85 * hot)[..., None] * np.array(_mix(color, WHITE, 0.75))
        light = np.clip(light * (level / 10), 0, 255)
        return Image.fromarray(light.astype(np.uint8)), x0, y0

    def _bloom_sprite(self, color, level: int) -> Image.Image:
        size = (self._px(150), self._px(130))
        sprite = Image.new("RGBA", size, (*_mix(color, WHITE, 0.25), 0))
        sprite.putalpha(_radial(*size, strength=level / 10))
        return sprite

    def _spark_sprite(self, color, level: int) -> Image.Image:
        size = self._px(14)
        sprite = Image.new("RGBA", (size, size), (*_mix(color, WHITE, 0.4), 0))
        sprite.putalpha(_radial(size, size, strength=min(1.0, level / 6 * 1.6)))
        return sprite

    def _beam_sprite(self, color, width: int, level: int) -> Image.Image:
        """Column of light rising from a lit key, fading upward and to the sides."""
        height = round(self.keyboard_top * 0.5)
        across = np.exp(-(np.linspace(-1, 1, width) ** 2) * 4)
        up = np.linspace(0, 1, height) ** 2.2
        alpha = np.outer(up, across) * (level / 10) * 220
        sprite = Image.new("RGBA", (width, height), (*_mix(color, WHITE, 0.2), 0))
        sprite.putalpha(Image.fromarray(alpha.astype(np.uint8)))
        return sprite

    def _ring_sprite(self, color, step: int) -> Image.Image:
        """Ripple that grows and fades after a hit (step 0..11)."""
        width = self._px(40 + step * 11)
        height = max(4, width // 2)
        sprite = Image.new("RGBA", (width, height), (*_mix(color, WHITE, 0.45), 0))
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).ellipse(
            (2, 2, width - 3, height - 3), outline=round(200 * (1 - step / 12)), width=self._px(3)
        )
        sprite.putalpha(mask.filter(ImageFilter.GaussianBlur(self._px(1))))
        return sprite

    def _hit_line(self) -> Image.Image:
        """Glowing rainbow strip along the top of the keyboard, twice as wide so it can scroll."""
        height = self._px(36)
        if self.theme.hit_line == "rainbow":
            hues = np.array([hsv(h, 0.75, 1.0) for h in range(360)], dtype=np.float64)
            columns = hues[(np.arange(self.width) * 360 // self.width) % 360]
        else:
            columns = np.broadcast_to(np.array(self.theme.hit_line, dtype=np.float64), (self.width, 3))
        rgb = np.broadcast_to(np.concatenate([columns, columns])[None], (height, 2 * self.width, 3))
        distance = np.abs(np.arange(height) - (height - self._px(3)))
        alpha = np.clip(np.exp(-distance / self._px(7)) * 190, 0, 255)
        alpha[distance <= self._px(2)] = 255
        rgba = np.dstack([rgb, np.broadcast_to(alpha[:, None], (height, 2 * self.width))])
        return Image.fromarray(rgba.astype(np.uint8))

    # frames

    def pressed(self, t: float) -> dict[int, int]:
        """Lit keys at video time t: pitch -> index of its note. A key lights on
        the frame nearest to the onset."""
        now = t + 0.5 / self.fps
        return {
            note.pitch: i
            for i, (note, end) in enumerate(zip(self.notes, self.ends))
            if note.onset < now < end and note.pitch in self.keys
        }

    def glow_levels(self, t: float) -> dict[int, tuple[int, int]]:
        """Shining keys: pitch -> (note index, intensity 1..10). A held key flashes
        at full intensity and settles; a released one keeps a short afterglow."""
        now = t + 0.5 / self.fps
        levels: dict[int, tuple[int, int]] = {}
        for i, (note, end) in enumerate(zip(self.notes, self.ends)):
            if not note.onset < now < end + AFTERGLOW_LIFE or note.pitch not in self.keys:
                continue
            held = 7 + 3 * np.exp(-max(min(t, end) - note.onset, 0) / 0.18)
            level = round(held if now < end else held * np.exp(-max(t - end, 0) / AFTERGLOW))
            if level >= 1 and (now < end or note.pitch not in levels):
                levels[note.pitch] = (i, level)
        return levels

    def frame(self, t: float) -> np.ndarray:
        image = self.background.copy()
        if self.sky:
            image = self.sky.draw(image, t)
        self._draw_beats(image, t)
        if self.theme.beams:
            self._draw_beams(image, t)
        self._draw_tiles(image, t)
        image.paste(self.keyboard, (0, self.keyboard_top))
        self._draw_hits(image, t)
        self._draw_header(image, t)
        self._draw_cards(image, t)
        self._draw_progress(image, t)
        return np.asarray(image)

    def _draw_beams(self, image: Image.Image, t: float) -> None:
        for pitch, i in self.pressed(t).items():
            key = self.keys[pitch]
            flash = np.exp(-max(t - self.notes[i].onset, 0) / 0.35)
            width = round((key.x1 - key.x0) * (3.4 if key.black else 2.4))
            beam = self._beam(self._color(i), width, round(5 + 5 * flash))
            x = round((key.x0 + key.x1 - width) / 2)
            image.paste(beam, (x, self.keyboard_top - beam.height), beam)

    def _draw_cards(self, image: Image.Image, t: float) -> None:
        if not self.cards:
            return
        moment = t - min(note.onset for note in self.notes)  # seconds of the piece
        for card, picture, x in self.cards:
            alpha = opacity(card, moment)
            if alpha <= 0:
                continue
            mask = picture.getchannel("A")
            if alpha < 1:
                mask = mask.point(lambda a: round(a * alpha))
            slide = round((1 - alpha) * self._px(28)) * (-1 if card.side == "left" else 1)
            y = round(self.height * 0.45) - picture.height // 2
            image.paste(picture, (x + slide, y), mask)

    def _color(self, i: int):
        return self.theme.color(self.notes[i].pitch, self.hands[i])

    def _y(self, moment: float, t: float) -> int:
        """Screen row of a moment in time; it reaches the keyboard exactly at it."""
        return self.keyboard_top - round((moment - t) * self.pixels_per_second)

    def _draw_beats(self, image: Image.Image, t: float) -> None:
        for beat in self.beats:
            if t <= beat <= t + self.lookahead:
                y = self._y(beat, t)
                line = self.background.crop((0, y - 1, self.width, y))
                image.paste(Image.blend(line, Image.new("RGB", line.size, (170, 180, 255)), 0.09), (0, y - 1))

    def _draw_tiles(self, image: Image.Image, t: float) -> None:
        visible = []
        for i, (note, end) in enumerate(zip(self.notes, self.ends)):
            key = self.keys.get(note.pitch)
            if key is not None and end > t and note.onset < t + self.lookahead + 0.2:
                visible.append((key.black, note.onset, end, key, self._color(i)))
        # black-key notes go on top of their white neighbours
        for black, onset, end, key, color in sorted(visible, key=lambda item: item[:2]):
            inset = self._px(1 if black else 3)
            x0, width = round(key.x0) + inset, max(2, round(key.x1) - round(key.x0) - 2 * inset)
            height = max(2, round((end - onset) * self.pixels_per_second))
            sprite = self._tile(width, height, color, black)
            image.paste(sprite, (x0 - self.glow_pad, self._y(onset, t) - height - self.glow_pad), sprite)

    def _draw_hits(self, image: Image.Image, t: float) -> None:
        top = self.keyboard_top
        if self.glowing_line:
            shift = round(t * 60 * self.unit) % self.width
            strip = self.hit_line.crop((shift, 0, shift + self.width, self.hit_line.height))
            image.paste(strip, (0, top - strip.height), strip)
        elif self.theme.hit_line != "off":
            image.paste(self.theme.hit_line, (0, top - self._px(3), self.width, top))
        pressed = self.pressed(t)
        glowing = {pitch: (i, 10) for pitch, i in pressed.items()}
        if self.theme.key_halo:
            glowing = self.glow_levels(t)
        for pitch, (i, level) in sorted(glowing.items(), key=lambda item: self.keys[item[0]].black):
            sprite, x0 = self._lit(pitch, self._color(i))
            mask = sprite if pitch in pressed else sprite.getchannel("A").point(lambda a: a * level // 10)
            image.paste(sprite, (x0, top), mask)
        if self.theme.key_halo:
            for pitch, (i, level) in glowing.items():
                halo, x, y = self._halo(pitch, self._color(i), level)
                box = (x, y, x + halo.width, y + halo.height)
                image.paste(ImageChops.screen(image.crop(box), halo), box)
        for pitch, i in pressed.items():
            key = self.keys[pitch]
            if not self.theme.key_halo:
                flash = np.exp(-max(t - self.notes[i].onset, 0) / 0.18)
                bloom = self._bloom(self._color(i), round(5 + 5 * flash))
                center = round((key.x0 + key.x1) / 2)
                image.paste(bloom, (center - bloom.width // 2, top - bloom.height // 2), bloom)
            line = (round(key.x0), top - self._px(3), round(key.x1), top)
            image.paste(_mix(self._color(i), WHITE, 0.6), line)
        self._draw_sparks(image, t)

    def _draw_sparks(self, image: Image.Image, t: float) -> None:
        life, count = self.theme.spark_life, self.theme.sparks
        for i, note in enumerate(self.notes):
            age = t + 0.5 / self.fps - note.onset
            if not 0 <= age < life or note.pitch not in self.keys:
                continue
            key = self.keys[note.pitch]
            center = (key.x0 + key.x1) / 2
            color = self._color(i)
            rng = np.random.default_rng(i)
            angles = rng.uniform(-1.1, 1.1, count)
            speeds = rng.uniform(90, 420 if self.theme.key_halo else 300, count) * self.unit
            colors = [color] * count
            trail = (0.0,)
            if self.theme.key_halo:
                palette = (color, _mix(color, WHITE, 0.6), _mix(color, SPARK_TINT, 0.55))
                colors = [palette[n % 3] for n in range(count)]
                trail = (0.0, 0.035, 0.07)
            step = int(age / 0.4 * 12)
            if self.theme.rings and step < 12:
                ring = self._ring(color, step)
                image.paste(ring, (round(center) - ring.width // 2, self.keyboard_top - ring.height // 2), ring)
            for lag, delay in enumerate(trail):
                then = age - delay
                if then < 0:
                    continue
                x = center + np.sin(angles) * speeds * then
                y = self.keyboard_top - np.cos(angles) * speeds * then + 240 * self.unit * then**2
                level = round(6 * (1 - age / life)) - 2 * lag
                if level < 1:
                    continue
                for px, py, tint in zip(x, y, colors):
                    sprite = self._spark(tint, level)
                    image.paste(sprite, (round(px) - sprite.width // 2, round(py) - sprite.height // 2), sprite)

    def _draw_header(self, image: Image.Image, t: float) -> None:
        ending = _fade(t, self.duration - 3.5, self.duration + 10, 1.2)
        opening = 0.0 if self.intro else _fade(t, 0.1, 8.0, 1.0)
        self._blend(image, self.header, (0, 0), max(opening, ending))
        if self.title_card:  # fully visible from the first frame, gone at `intro`
            self._blend(image, self.title_card, (0, 0), float(np.clip((self.intro - t) / 0.8, 0, 1)))
        if self.credit:
            picture, x, y = self.credit
            shown = float(np.clip((t - self.intro) / 0.8, 0, 1))
            self._blend(image, picture, (x, y), shown * (1 - min(1.0, ending * 3)))

    def _blend(self, image: Image.Image, layer: Image.Image, position, alpha: float) -> None:
        if alpha <= 0:
            return
        mask = layer.getchannel("A")
        if alpha < 1:
            mask = mask.point(lambda a: round(a * alpha))
        image.paste(layer, position, mask)

    def _draw_progress(self, image: Image.Image, t: float) -> None:
        height = self._px(4)
        image.paste((38, 36, 62), (0, 0, self.width, height))
        done = round(self.width * min(max(t / self.duration, 0), 1))
        if done:
            left, right = self.theme.hands["left"].accent, self.theme.hands["right"].accent
            ramp = _gradient(self.width, height, left, left)
            blend = Image.linear_gradient("L").rotate(90).resize((self.width, height))
            ramp.paste(right, (0, 0), blend)
            image.paste(ramp.crop((0, 0, done, height)), (0, 0))

    def frames(self, times: Sequence[float]) -> Iterator[np.ndarray]:
        for t in times:
            yield self.frame(t)
