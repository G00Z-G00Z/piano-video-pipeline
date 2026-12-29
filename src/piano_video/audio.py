"""Synthesize the recording to audio and read its notes."""

import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Note:
    onset: float
    duration: float
    pitch: int
    velocity: int
    id: str = ""


def read_notes(midi: Path) -> list[Note]:
    import partitura

    notes = partitura.load_performance_midi(str(midi)).note_array()
    return sorted(
        (
            Note(float(n["onset_sec"]), float(n["duration_sec"]), int(n["pitch"]), int(n["velocity"]), str(n["id"]))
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


def _ffmpeg(arguments: list[str]) -> bytes:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("falta ffmpeg (usa el contenedor de Docker)")
    try:
        return subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", *arguments], check=True, capture_output=True
        ).stdout
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"ffmpeg no pudo leer el audio: {stderr_tail(error.stderr)}") from error


def decode(audio: Path, wav: Path, sample_rate: int = 48000) -> None:
    """Decode any format ffmpeg knows to a stereo WAV."""
    wav.parent.mkdir(parents=True, exist_ok=True)
    _ffmpeg(["-i", str(audio), "-vn", "-ac", "2", "-ar", str(sample_rate), "-c:a", "pcm_s16le", str(wav)])


def read_samples(audio: Path, sample_rate: int) -> np.ndarray:
    """Mono float samples, for analysis."""
    raw = _ffmpeg(["-i", str(audio), "-vn", "-ac", "1", "-ar", str(sample_rate), "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype=np.float32)


def pad_wav(source: Path, target: Path, lead: float, duration: float) -> None:
    """Copy a 16-bit WAV with silence before and after it, so it lasts `duration`.
    The file's own start and end get a short fade to avoid clicks."""
    with wave.open(str(source), "rb") as handle:
        params = handle.getparams()
        data = np.frombuffer(handle.readframes(params.nframes), dtype="<i2")
    rate, channels = params.framerate, params.nchannels
    samples = data.reshape(-1, channels).astype(np.float64)
    for length, edge in ((int(0.02 * rate), 1), (int(0.25 * rate), -1)):
        length = min(length, len(samples))
        if length:
            ramp = np.linspace(0, 1, length)[::edge, None]
            part = slice(None, length) if edge == 1 else slice(-length, None)
            samples[part] *= ramp
    before = round(lead * rate)
    total = max(round(duration * rate), before + len(samples))
    padded = np.zeros((total, channels), dtype="<i2")
    padded[before : before + len(samples)] = np.round(samples)
    with wave.open(str(target), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(padded.tobytes())


def stderr_tail(stderr: bytes | str | None, lines: int = 10) -> str:
    """Last lines of a tool's stderr, for error messages."""
    if not stderr:
        return "sin salida de error"
    text = stderr.decode(errors="replace") if isinstance(stderr, bytes) else stderr
    return "\n".join(text.strip().splitlines()[-lines:])
