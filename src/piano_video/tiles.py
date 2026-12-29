"""Falling-notes ("tiles") renderer: an 88-key keyboard with notes falling onto it.

Sprites (tiles, lit keys, glows) are drawn once with Pillow and pasted per frame,
which keeps 1080p60 renders fast.
"""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from piano_video.audio import Note
from piano_video.text import font, serif_font

LOWEST, HIGHEST = 21, 108  # A0 .. C8
BLACK_PITCH_CLASSES = {1, 3, 6, 8, 10}

BACKGROUND_TOP, BACKGROUND_BOTTOM = (9, 11, 22), (27, 22, 44)
COLORS = {"right": (64, 208, 214), "left": (255, 154, 108)}
WHITE = (255, 255, 255)
GLOW_PAD = 20
SPARK_LIFE = 0.5
SPARK_COUNT = 10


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
    ):
        self.notes = list(notes)
        self.hands = list(hands) if hands else split_hands([n.pitch for n in self.notes])
        self.ends = visual_ends(self.notes)
        self.width, self.height, self.fps = width, height, fps
        self.duration = duration or max(self.ends) + 2.0
        self.beats = list(beats)
        self.unit = height / 1080
        self.keys = key_layout(width)
        self.keyboard_h = round(height * 0.17)
        self.keyboard_top = height - self.keyboard_h
        # a whole number of pixels per frame, so the fall is perfectly even
        self.step = max(1, round(self.keyboard_top / 3.3 / fps))
        self.pixels_per_second = self.step * fps
        self.lookahead = self.keyboard_top / self.pixels_per_second
        self.background = self._background()
        self.keyboard = self._keyboard()
        self.header = self._header(title, composer)
        self._lit = lru_cache(maxsize=None)(self._lit_key)
        self._tile = lru_cache(maxsize=None)(self._tile_sprite)
        self._bloom = lru_cache(maxsize=None)(self._bloom_sprite)
        self._spark = lru_cache(maxsize=None)(self._spark_sprite)

    def _px(self, value: float) -> int:
        return max(1, round(value * self.unit))

    # static layers

    def _background(self) -> Image.Image:
        image = _gradient(self.width, self.height, BACKGROUND_TOP, BACKGROUND_BOTTOM).convert("RGBA")
        lines = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(lines)
        for pitch, key in self.keys.items():
            if pitch % 12 in (0, 5):  # octave line at C, a fainter one at F
                alpha = 30 if pitch % 12 == 0 else 12
                x = round(key.x0)
                draw.line((x, 0, x, self.keyboard_top), fill=(190, 200, 255, alpha), width=self._px(1.5))
        image.alpha_composite(lines)
        return image.convert("RGB")

    def _keyboard(self) -> Image.Image:
        width, height = self.width, self.keyboard_h
        keys = Image.new("RGB", (width, height), (6, 6, 10))
        face = _gradient(width, height, (206, 208, 216), (248, 248, 250))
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
        width, height = self.width, round(self.height * 0.24)
        layer = Image.new("RGBA", (width, height), (*BACKGROUND_TOP, 0))
        scrim = Image.new("L", (1, height))
        scrim.putdata([round(232 * (1 - (i / height) ** 4)) for i in range(height)])
        layer.putalpha(scrim.resize((width, height)))
        draw = ImageDraw.Draw(layer)
        draw.text(
            (width / 2, height * 0.32), title, font=serif_font(self._px(76)),
            fill=(244, 240, 232, 255), anchor="mm",
        )
        rule_y, half = round(height * 0.52), self._px(60)
        draw.line(
            (width / 2 - half, rule_y, width / 2 + half, rule_y),
            fill=(*_mix(COLORS["left"], COLORS["right"], 0.5), 190), width=self._px(2),
        )
        spacing, name = self._px(6), composer.upper()
        small = font(self._px(24))
        total = sum(draw.textlength(c, font=small) + spacing for c in name) - spacing
        x = (width - total) / 2
        for char in name:
            draw.text((x, height * 0.66), char, font=small, fill=(178, 182, 204, 255), anchor="lm")
            x += draw.textlength(char, font=small) + spacing
        return layer

    # sprites

    def _tile_sprite(self, width: int, height: int, hand: str, black: bool) -> Image.Image:
        color = COLORS[hand]
        if black:
            color = _mix(color, (20, 16, 50), 0.28)
        pad, s = GLOW_PAD, 3  # supersampling
        size = (width + 2 * pad, height + 2 * pad)
        box = (pad * s, pad * s, (pad + width) * s - 1, (pad + height) * s - 1)
        radius = min(self._px(9), width // 2, height // 2) * s

        mask = Image.new("L", (size[0] * s, size[1] * s), 0)
        ImageDraw.Draw(mask).rounded_rectangle(box, radius=radius, fill=255)
        mask = mask.resize(size, Image.LANCZOS)

        glow = mask.filter(ImageFilter.GaussianBlur(self._px(8)))
        sprite = Image.new("RGBA", size, (*color, 0))
        sprite.putalpha(glow.point(lambda a: round(a * 0.7)))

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
        return sprite

    def _lit_key(self, pitch: int, hand: str) -> tuple[Image.Image, int]:
        key, color = self.keys[pitch], COLORS[hand]
        x0 = round(key.x0) + (0 if key.black else 1)
        width = max(1, round(key.x1) - (0 if key.black else 1) - x0 + 1)
        height = self._black_height() + 1 if key.black else self.keyboard_h - self._px(4) + 1
        ramp = _gradient(width, height, _mix(color, WHITE, 0.55), color).convert("RGBA")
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

    def _bloom_sprite(self, hand: str, level: int) -> Image.Image:
        size = (self._px(150), self._px(130))
        sprite = Image.new("RGBA", size, (*_mix(COLORS[hand], WHITE, 0.25), 0))
        sprite.putalpha(_radial(*size, strength=level / 10))
        return sprite

    def _spark_sprite(self, hand: str, level: int) -> Image.Image:
        size = self._px(14)
        sprite = Image.new("RGBA", (size, size), (*_mix(COLORS[hand], WHITE, 0.55), 0))
        sprite.putalpha(_radial(size, size, strength=min(1.0, level / 6 * 1.6)))
        return sprite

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

    def frame(self, t: float) -> np.ndarray:
        image = self.background.copy()
        self._draw_beats(image, t)
        self._draw_tiles(image, t)
        image.paste(self.keyboard, (0, self.keyboard_top))
        self._draw_hits(image, t)
        self._draw_header(image, t)
        self._draw_progress(image, t)
        return np.asarray(image)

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
        for note, end, hand in zip(self.notes, self.ends, self.hands):
            key = self.keys.get(note.pitch)
            if key is not None and end > t and note.onset < t + self.lookahead + 0.2:
                visible.append((key.black, note.onset, end, key, hand))
        # black-key notes go on top of their white neighbours
        for black, onset, end, key, hand in sorted(visible, key=lambda item: item[:2]):
            inset = self._px(1 if black else 3)
            x0, width = round(key.x0) + inset, max(2, round(key.x1) - round(key.x0) - 2 * inset)
            height = max(2, round((end - onset) * self.pixels_per_second))
            sprite = self._tile(width, height, hand, black)
            image.paste(sprite, (x0 - GLOW_PAD, self._y(onset, t) - height - GLOW_PAD), sprite)

    def _draw_hits(self, image: Image.Image, t: float) -> None:
        top = self.keyboard_top
        image.paste((120, 104, 170), (0, top - self._px(3), self.width, top))
        pressed = self.pressed(t)
        for pitch, i in sorted(pressed.items(), key=lambda item: self.keys[item[0]].black):
            sprite, x0 = self._lit(pitch, self.hands[i])
            image.paste(sprite, (x0, top), sprite)
        for pitch, i in pressed.items():
            key = self.keys[pitch]
            flash = np.exp(-max(t - self.notes[i].onset, 0) / 0.18)
            bloom = self._bloom(self.hands[i], round(5 + 5 * flash))
            center = round((key.x0 + key.x1) / 2)
            image.paste(bloom, (center - bloom.width // 2, top - bloom.height // 2), bloom)
            line = (round(key.x0), top - self._px(3), round(key.x1), top)
            image.paste(_mix(COLORS[self.hands[i]], WHITE, 0.6), line)
        self._draw_sparks(image, t)

    def _draw_sparks(self, image: Image.Image, t: float) -> None:
        for i, note in enumerate(self.notes):
            age = t + 0.5 / self.fps - note.onset
            if not 0 <= age < SPARK_LIFE or note.pitch not in self.keys:
                continue
            key = self.keys[note.pitch]
            rng = np.random.default_rng(i)
            angles = rng.uniform(-1.1, 1.1, SPARK_COUNT)
            speeds = rng.uniform(90, 300, SPARK_COUNT) * self.unit
            x = (key.x0 + key.x1) / 2 + np.sin(angles) * speeds * age
            y = self.keyboard_top - np.cos(angles) * speeds * age + 240 * self.unit * age**2
            sprite = self._spark(self.hands[i], max(1, round(6 * (1 - age / SPARK_LIFE))))
            for px, py in zip(x, y):
                image.paste(sprite, (round(px) - sprite.width // 2, round(py) - sprite.height // 2), sprite)

    def _draw_header(self, image: Image.Image, t: float) -> None:
        alpha = max(_fade(t, 0.1, 8.0, 1.0), _fade(t, self.duration - 3.5, self.duration + 10, 1.2))
        if alpha <= 0:
            return
        mask = self.header.getchannel("A")
        if alpha < 1:
            mask = mask.point(lambda a: round(a * alpha))
        image.paste(self.header, (0, 0), mask)

    def _draw_progress(self, image: Image.Image, t: float) -> None:
        height = self._px(4)
        image.paste((38, 36, 62), (0, 0, self.width, height))
        done = round(self.width * min(max(t / self.duration, 0), 1))
        if done:
            ramp = _gradient(self.width, height, COLORS["left"], COLORS["left"])
            blend = Image.linear_gradient("L").rotate(90).resize((self.width, height))
            ramp.paste(COLORS["right"], (0, 0), blend)
            image.paste(ramp.crop((0, 0, done, height)), (0, 0))

    def frames(self, times: Sequence[float]) -> Iterator[np.ndarray]:
        for t in times:
            yield self.frame(t)
