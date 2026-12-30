"""Synthesize a MIDI file with FluidSynth."""

from pathlib import Path

from piano_video.adapters import process


def synthesize(midi: Path, soundfont: Path, wav: Path, sample_rate: int = 48000) -> None:
    if not soundfont.is_file():
        raise RuntimeError(f"no existe el soundfont {soundfont}")
    process.run(
        ["fluidsynth", "-ni", "-q", "-g", "0.6", "-r", str(sample_rate), "-F", str(wav), str(soundfont), str(midi)]
    )
