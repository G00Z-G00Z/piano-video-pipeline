from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from piano_video.application.ports import Tools
from piano_video.application.render import RenderPiece
from piano_video.domain.errors import ConfigError
from piano_video.domain.hands import HandSection
from piano_video.domain.notes import LEFT, RIGHT, Note
from piano_video.domain.settings import AudioSettings, Piece, RenderSettings, Style, VideoFormat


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
        # a thumbnail draws its own short run, at its own size
        name = "cover_frames" if kwargs["workdir"].name == "thumbnail" else "frames"
        self.calls[name] = dict(kwargs, notes=notes, pedals=pedals)
        return Path("frames")

    def stream(self, notes, pedals, **kwargs):
        return nullcontext(self.render(notes, pedals, **kwargs))

    def write(self, overlay, video, style, path):
        self.calls["overlay"] = overlay

    def write_cover(self, cover, style, path):
        self.calls["cover"] = cover

    def thumbnail(self, frames, **kwargs):
        self.calls["thumbnail"] = kwargs

    def check(self, render):
        self.calls["check"] = render

    def video(self, frames, **kwargs):
        self.calls["video"] = kwargs

    def still(self, frames, **kwargs):
        self.calls["still"] = kwargs


def piece(tmp_path, score=None, split="auto", sections=()):
    audio = AudioSettings("file", file=tmp_path / "a.mp3", offset=-2.0, scale=1.5)
    style = Style(tmp_path / "bg.png", "#000000", "#ffffff", split=split, sections=sections)
    return Piece(tmp_path, "T", "C", "Ana", tmp_path / "a.mid", score, VideoFormat(1920, 1080, 60),
                 audio, style, ())


def run(tmp_path, fake, at=None, **kwargs):
    tools = Tools(midi=fake, audio=fake, matcher=fake, visualizer=fake, text=fake, compositor=fake)
    return RenderPiece(tools, fake.logs.append)(piece(tmp_path, **kwargs), tmp_path / "out", at=at).path


def test_notes_and_audio_share_one_timeline(tmp_path):
    fake = Fake()
    assert run(tmp_path, fake) == tmp_path / "out" / f"{tmp_path.name}.mp4"
    frames, video = fake.calls["frames"], fake.calls["video"]
    first = frames["notes"][0]
    assert first.onset == pytest.approx(1.5)  # MIDI times scaled onto the recording's clock
    assert frames["preroll"] + first.onset == pytest.approx(3.5 + 3.0, abs=1 / 60)  # default keyboard and speed
    assert video["audio_delay"] == pytest.approx(frames["preroll"] + 2.0)
    assert frames["first"] == 0 and frames["count"] == video["frame_count"]


def channels(fake):
    return [n.channel for n in fake.calls["frames"]["notes"]]


def warned(fake, *parts):
    return any(line.startswith("AVISO") and all(p in line for p in parts) for line in fake.logs)


@pytest.mark.parametrize(
    "split, score, expected",
    [
        ("auto", False, [RIGHT, RIGHT]),
        ("auto", True, [LEFT, RIGHT]),
        ("pitch", False, [RIGHT, LEFT]),
        ("pitch", True, [LEFT, RIGHT]),
        ("smart", False, [RIGHT, LEFT]),
        ("smart", True, [LEFT, RIGHT]),
        ("off", False, [RIGHT, RIGHT]),
        ("off", True, [RIGHT, RIGHT]),
    ],
)
def test_the_split_setting_decides_the_hands(tmp_path, split, score, expected):
    fake = Fake(hands={0: "left", 1: "right"})  # the opposite of what the pitch would say
    run(tmp_path, fake, score=tmp_path / "s.musicxml" if score else None, split=split)
    assert channels(fake) == expected


def test_off_never_reads_the_score(tmp_path):
    fake = Fake(fail_match=True)
    run(tmp_path, fake, score=tmp_path / "s.musicxml", split="off")
    assert not warned(fake)


@pytest.mark.parametrize("split", ["auto", "pitch"])
def test_unmatched_notes_of_a_score_match_go_by_pitch(tmp_path, split):
    fake = Fake(hands={0: "left"})
    run(tmp_path, fake, score=tmp_path / "s.musicxml", split=split)
    assert channels(fake) == [LEFT, LEFT]


@pytest.mark.parametrize("fake", [Fake(fail_match=True), Fake(hands={})], ids=["error", "no matches"])
def test_an_unusable_score_is_not_split_in_auto(tmp_path, fake):
    run(tmp_path, fake, score=tmp_path / "s.musicxml")
    assert channels(fake) == [RIGHT, RIGHT]
    assert warned(fake, "no se pudo usar la partitura", "un solo color")


def test_an_unusable_score_is_guessed_by_pitch_when_asked(tmp_path):
    fake = Fake(fail_match=True)
    run(tmp_path, fake, score=tmp_path / "s.musicxml", split="pitch")
    assert channels(fake) == [RIGHT, LEFT]
    assert warned(fake, "two parts", "por altura")


def test_preview_renders_only_a_short_run_up_to_the_frame(tmp_path):
    fake = Fake()
    assert run(tmp_path, fake, at=8.0) == tmp_path / "out" / "preview.png"
    frames = fake.calls["frames"]
    assert frames["first"] + frames["count"] - 1 == 480
    assert frames["count"] <= 3 * 60 + 1
    assert fake.calls["still"]["at"] == 8.0 and "video" not in fake.calls


def test_preview_outside_the_video_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="--at"):
        run(tmp_path, Fake(), at=999)


def test_the_result_carries_the_piece_and_its_warnings(tmp_path):
    fake = Fake(fail_match=True)
    tools = Tools(midi=fake, audio=fake, matcher=fake, visualizer=fake, text=fake, compositor=fake)
    result = RenderPiece(tools, fake.logs.append)(piece(tmp_path, tmp_path / "s.musicxml"), tmp_path / "out")
    assert (result.title, result.composer, result.pianist) == ("T", "C", "Ana")
    assert result.duration > 0 and result.path.suffix == ".mp4"
    assert any("no se pudo usar la partitura" in warning for warning in result.warnings)


def use_case(fake):
    tools = Tools(midi=fake, audio=fake, matcher=fake, visualizer=fake, text=fake, compositor=fake)
    return RenderPiece(tools, fake.logs.append)


def test_render_also_writes_the_thumbnail(tmp_path):
    fake = Fake()
    result = use_case(fake)(piece(tmp_path), tmp_path / "out")
    assert result.thumbnail == tmp_path / "out" / f"{tmp_path.name}.jpg"
    assert fake.calls["thumbnail"]["output"] == result.thumbnail
    cover = fake.calls["cover"]
    assert (cover.title, cover.composer, cover.pianist) == ("T", "C", "Ana")
    drawn = fake.calls["cover_frames"]
    assert drawn["count"] == 3 * 60 + 1 and drawn["first"] == 0  # not a second pass over the video
    assert (drawn["video"].width, drawn["video"].height) == (1920, 1080)


def test_thumbnail_draws_what_render_does_without_the_audio(tmp_path):
    rendered, alone = Fake(), Fake()
    use_case(rendered)(piece(tmp_path), tmp_path / "out")
    alone.decode = alone.synthesize = None  # calling either would fail
    result = use_case(alone).thumbnail(piece(tmp_path), tmp_path / "out")
    assert result.path == result.thumbnail == tmp_path / "out" / f"{tmp_path.name}.jpg"
    assert result.duration is None
    assert "video" not in alone.calls and "frames" not in alone.calls
    assert alone.calls["cover"] == rendered.calls["cover"]
    one, other = rendered.calls["cover_frames"], alone.calls["cover_frames"]
    # the recording's speed (scale 1.5 in this piece) does not reach the thumbnail
    assert {k: v for k, v in one.items() if k != "workdir"} == {k: v for k, v in other.items() if k != "workdir"}


def test_preview_draws_no_thumbnail(tmp_path):
    fake = Fake()
    result = use_case(fake)(piece(tmp_path), tmp_path / "out", at=8.0)
    assert result.thumbnail is None and "thumbnail" not in fake.calls


@pytest.mark.parametrize("split, expected", [("pitch", [LEFT, LEFT]), ("off", [RIGHT, RIGHT])])
def test_sections_override_every_split_but_off(tmp_path, split, expected):
    fake = Fake(hands={0: "right", 1: "right"})
    sections = (HandSection(0.0, 10.0, 100),)
    run(tmp_path, fake, score=tmp_path / "s.musicxml", split=split, sections=sections)
    assert channels(fake) == expected


@pytest.mark.parametrize("transport", ["pipe", "png"])
def test_the_frame_transport_setting_picks_how_frames_are_drawn(tmp_path, transport):
    class Spy(Fake):
        def stream(self, notes, pedals, **kwargs):
            self.calls.setdefault("streamed", []).append(kwargs["count"])
            return super().stream(notes, pedals, **kwargs)

    fake = Spy()
    settings = replace(piece(tmp_path), render=RenderSettings(frames=transport, preset="fast"))
    use_case(fake)(settings, tmp_path / "out")
    assert len(fake.calls.get("streamed", [])) == (2 if transport == "pipe" else 0)  # video and thumbnail
    assert fake.calls["video"]["render"] == settings.render == fake.calls["check"]


def test_a_preview_never_streams(tmp_path):
    fake = Fake()
    fake.stream = None  # calling it would fail
    use_case(fake)(piece(tmp_path), tmp_path / "out", at=8.0)
    assert "still" in fake.calls
