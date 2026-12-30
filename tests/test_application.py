from pathlib import Path

import numpy as np
import pytest

from piano_video.application.ports import Tools
from piano_video.application.render import RenderPiece
from piano_video.domain.notes import Note
from piano_video.domain.settings import AudioSettings, Piece, Style, VideoFormat


class Fake:
    """Stands in for every port and records what it was asked for."""

    def __init__(self, hands=None, fail_match=False):
        self.calls, self.logs = {}, []
        self.hands, self.fail_match = hands or {}, fail_match

    def read(self, path):
        return [Note(1.0, 0.5, 72, 80), Note(2.0, 0.5, 48, 80)], []

    def synthesize(self, midi, soundfont, wav):
        pass

    def decode(self, source, wav):
        pass

    def seconds(self, wav):
        return 4.0

    def samples(self, wav):
        return np.zeros(1)

    def match(self, score, midi, notes):
        if self.fail_match:
            raise ValueError("two parts")
        return self.hands

    def render(self, notes, pedals, **kwargs):
        self.calls["frames"] = dict(kwargs, notes=notes)
        return Path("frames")

    def write(self, overlay, video, style, path):
        self.calls["overlay"] = overlay

    def video(self, frames, **kwargs):
        self.calls["video"] = kwargs

    def still(self, frames, **kwargs):
        self.calls["still"] = kwargs


def piece(tmp_path, score=None):
    audio = AudioSettings("file", file=tmp_path / "a.mp3", offset=-2.0, scale=1.5)
    style = Style(tmp_path / "bg.png", "#000000", "#ffffff")
    return Piece(tmp_path, "T", "C", "Ana", tmp_path / "a.mid", score, VideoFormat(1920, 1080, 60),
                 audio, style, ())


def run(tmp_path, fake, at=None, **kwargs):
    tools = Tools(midi=fake, audio=fake, matcher=fake, visualizer=fake, text=fake, compositor=fake)
    return RenderPiece(tools, fake.logs.append)(piece(tmp_path, **kwargs), tmp_path / "out", at=at)


def test_notes_and_audio_share_one_timeline(tmp_path):
    fake = Fake()
    assert run(tmp_path, fake) == tmp_path / "out" / f"{tmp_path.name}.mp4"
    frames, video = fake.calls["frames"], fake.calls["video"]
    first = frames["notes"][0]
    assert first.onset == pytest.approx(1.5)  # MIDI times scaled onto the recording's clock
    assert frames["preroll"] + first.onset == pytest.approx(3.5 + 3.0, abs=1 / 60)  # default keyboard and speed
    assert video["audio_delay"] == pytest.approx(frames["preroll"] + 2.0)
    assert frames["first"] == 0 and frames["count"] == video["frame_count"]


def test_without_a_score_hands_are_split_by_pitch_with_a_warning(tmp_path):
    fake = Fake()
    run(tmp_path, fake)
    assert [n.channel for n in fake.calls["frames"]["notes"]] == [0, 1]
    assert any("por altura" in line for line in fake.logs)


def test_the_score_match_decides_the_hands(tmp_path):
    fake = Fake(hands={0: "left", 1: "right"})
    run(tmp_path, fake, score=tmp_path / "s.musicxml")
    assert [n.channel for n in fake.calls["frames"]["notes"]] == [1, 0]
    assert not any("por altura" in line for line in fake.logs)


def test_an_unusable_score_falls_back_with_a_warning(tmp_path):
    fake = Fake(fail_match=True)
    run(tmp_path, fake, score=tmp_path / "s.musicxml")
    assert any("two parts" in line and "por altura" in line for line in fake.logs)


def test_preview_renders_only_a_short_run_up_to_the_frame(tmp_path):
    fake = Fake()
    assert run(tmp_path, fake, at=8.0) == tmp_path / "out" / "preview.png"
    frames = fake.calls["frames"]
    assert frames["first"] + frames["count"] - 1 == 480
    assert frames["count"] <= 3 * 60 + 1
    assert fake.calls["still"]["at"] == 8.0 and "video" not in fake.calls


def test_preview_outside_the_video_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="--at"):
        run(tmp_path, Fake(), at=999)
