"""Synthesize the recording to audio and read its notes."""

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Note:
    onset: float
    duration: float
    pitch: int
    velocity: int


def read_notes(midi: Path) -> list[Note]:
    import partitura

    notes = partitura.load_performance_midi(str(midi)).note_array()
    return sorted(
        (
            Note(float(n["onset_sec"]), float(n["duration_sec"]), int(n["pitch"]), int(n["velocity"]))
            for n in notes
        ),
        key=lambda note: (note.onset, note.pitch),
    )


def synthesize(midi: Path, soundfont: Path, wav: Path, sample_rate: int = 48000) -> None:
    """Render the MIDI file to WAV with FluidSynth."""
    if shutil.which("fluidsynth") is None:
        raise RuntimeError("falta fluidsynth (usa el contenedor de Docker)")
    if not soundfont.is_file():
        raise RuntimeError(f"no existe el soundfont {soundfont}")
    wav.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            [
                "fluidsynth", "-ni", "-q", "-g", "0.6", "-r", str(sample_rate),
                "-F", str(wav), str(soundfont), str(midi),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"fluidsynth falló (código {error.returncode}): {stderr_tail(error.stderr)}"
        ) from error


def stderr_tail(stderr: bytes | str | None, lines: int = 10) -> str:
    """Last lines of a tool's stderr, for error messages."""
    if not stderr:
        return "sin salida de error"
    text = stderr.decode(errors="replace") if isinstance(stderr, bytes) else stderr
    return "\n".join(text.strip().splitlines()[-lines:])
