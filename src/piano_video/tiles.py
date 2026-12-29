"""Falling-notes ("tiles") renderer: an 88-key keyboard with notes falling onto it."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from piano_video.audio import Note
from piano_video.text import draw_header

LOWEST, HIGHEST = 21, 108  # A0 .. C8
BLACK_PITCH_CLASSES = {1, 3, 6, 8, 10}

BACKGROUND = (18, 20, 28)
COLORS = {"right": (86, 156, 255), "left": (255, 170, 64)}
PRESSED = {"right": (150, 200, 255), "left": (255, 205, 130)}


@dataclass(frozen=True)
class Key:
    x0: float
    x1: float
    black: bool


def split_hands(pitches: Sequence[int], split: int = 60) -> list[str]:
    """Guess the hand by pitch: below `split` (middle C) is the left hand."""
    return ["left" if pitch < split else "right" for pitch in pitches]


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


class TilesRenderer:
    def __init__(
        self,
        notes: Sequence[Note],
        width: int,
        height: int,
        title: str,
        composer: str,
        lookahead: float = 3.0,
    ):
        self.notes = list(notes)
        self.hands = split_hands([n.pitch for n in self.notes])
        self.width, self.height = width, height
        self.keys = key_layout(width)
        self.keyboard_h = round(height * 0.18)
        self.keyboard_top = height - self.keyboard_h
        self.header_h = round(height * 0.11)
        self.pixels_per_second = (self.keyboard_top - self.header_h) / lookahead
        self.lookahead = lookahead
        self.title, self.composer = title, composer

    def frame(self, t: float) -> np.ndarray:
        image = Image.new("RGB", (self.width, self.height), BACKGROUND)
        draw = ImageDraw.Draw(image)
        pressed: dict[int, str] = {}
        visible = []
        for note, hand in zip(self.notes, self.hands):
            end = note.onset + note.duration
            if note.onset <= t < end:
                pressed[note.pitch] = hand
            key = self.keys.get(note.pitch)
            if key is not None and end >= t and note.onset <= t + self.lookahead:
                visible.append((key.black, note, key, hand))
        # black-key notes go on top of their white neighbours
        for _, note, key, hand in sorted(visible, key=lambda item: item[0]):
            end = note.onset + note.duration
            bottom = self.keyboard_top - (note.onset - t) * self.pixels_per_second
            top = self.keyboard_top - (end - t) * self.pixels_per_second
            bottom = min(bottom, self.keyboard_top)
            draw.rounded_rectangle(
                (key.x0 + 2, max(top, self.header_h), key.x1 - 2, bottom),
                radius=6,
                fill=COLORS[hand],
            )
        self._draw_keyboard(draw, pressed)
        draw.rectangle((0, 0, self.width, self.header_h), fill=BACKGROUND)
        draw_header(draw, self.width, self.header_h, self.title, self.composer, (235, 235, 240))
        return np.asarray(image)

    def _draw_keyboard(self, draw: ImageDraw.ImageDraw, pressed: dict[int, str]) -> None:
        top, bottom = self.keyboard_top, self.height
        draw.rectangle((0, top - 4, self.width, top), fill=(200, 40, 60))
        black_bottom = top + self.keyboard_h * 0.62
        for black in (False, True):
            for pitch, key in self.keys.items():
                if key.black != black:
                    continue
                hand = pressed.get(pitch)
                if black:
                    fill = PRESSED[hand] if hand else (20, 20, 22)
                    draw.rectangle((key.x0, top, key.x1, black_bottom), fill=fill)
                else:
                    fill = PRESSED[hand] if hand else (245, 245, 245)
                    draw.rectangle((key.x0, top, key.x1 - 1, bottom), fill=fill, outline=(60, 60, 60))

    def frames(self, times: Sequence[float]) -> Iterator[np.ndarray]:
        for t in times:
            yield self.frame(t)
