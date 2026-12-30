"""Find where a MIDI performance sits inside an audio recording of it.

The audio onset strength (spectral flux) is cross-correlated with the MIDI note
onsets: once over the whole piece to find offset and tempo scale, then in several
windows to refine both and to tell whether it is really the same take.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from piano_video.domain.notes import Note

SAMPLE_RATE = 22050
HOP = 220  # about 10 ms
FRAME = 1024
RATE = SAMPLE_RATE / HOP
# Where an attack sits inside the analysis frame that reports it (calibrated on tones).
FRAME_DELAY = 0.75 * FRAME / SAMPLE_RATE
SCALES = np.arange(0.97, 1.03 + 1e-9, 0.0005)
SEARCH = 0.3  # seconds searched around the global offset in each window
WINDOW_SECONDS = 10.0

MIN_CONFIDENCE, WARN_CONFIDENCE = 0.2, 0.35
MAX_RESIDUAL, WARN_RESIDUAL = 0.05, 0.025
WARN_SCALE = 0.005


class AlignmentError(ValueError):
    pass


@dataclass(frozen=True)
class Window:
    start: float  # MIDI seconds
    end: float
    correlation: float
    residual: float  # seconds left after applying offset and scale


@dataclass(frozen=True)
class AudioAlignment:
    """audio_seconds = midi_seconds * scale + offset"""

    offset: float
    scale: float
    confidence: float
    windows: tuple[Window, ...] = ()
    warnings: tuple[str, ...] = ()

    def to_audio(self, midi_seconds: float) -> float:
        return midi_seconds * self.scale + self.offset

    def to_midi(self, audio_seconds: float) -> float:
        return (audio_seconds - self.offset) / self.scale

    def apply(self, notes: Sequence[Note], delay: float = 0.0) -> list[Note]:
        """Notes moved to the audio timeline, plus an extra delay."""
        return [
            Note(self.to_audio(n.onset) + delay, n.duration * self.scale, n.pitch, n.velocity, n.id)
            for n in notes
        ]


def _smooth(envelope: np.ndarray) -> np.ndarray:
    kernel = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
    return np.convolve(envelope, kernel / kernel.sum(), mode="same")


def onset_envelope(samples: np.ndarray) -> np.ndarray:
    """Half-wave rectified spectral flux, one value per hop."""
    samples = np.concatenate([np.zeros(FRAME), np.asarray(samples, dtype=float)])
    frames = np.lib.stride_tricks.sliding_window_view(samples, FRAME)[::HOP]
    window = np.hanning(FRAME)
    spectra = np.concatenate(
        [
            np.log1p(100 * np.abs(np.fft.rfft(frames[i : i + 512] * window, axis=1)))
            for i in range(0, len(frames), 512)
        ]
    )
    flux = np.maximum(np.diff(spectra, axis=0, prepend=spectra[:1]), 0).sum(axis=1)
    local = np.convolve(flux, np.ones(51) / 51, mode="same")
    return _smooth(np.maximum(flux - local, 0))


def _envelope_times(count: int) -> np.ndarray:
    # the signal was padded with one frame of silence in front
    return np.arange(count) * HOP / SAMPLE_RATE - FRAME / SAMPLE_RATE + FRAME_DELAY


def _midi_envelope(onsets: np.ndarray, weights: np.ndarray, length: int) -> np.ndarray:
    """Impulses on the same grid as the audio envelope; index 0 is MIDI time 0."""
    envelope = np.zeros(length)
    positions = onsets * RATE
    low = np.floor(positions).astype(int)
    fraction = positions - low
    for index, share in ((low, 1 - fraction), (low + 1, fraction)):
        keep = (index >= 0) & (index < length)
        np.add.at(envelope, index[keep], (weights * share)[keep])
    return _smooth(envelope)


def _peak(values: np.ndarray) -> float:
    """Index of the maximum, refined with a parabola."""
    i = int(np.argmax(values))
    if 0 < i < len(values) - 1:
        a, b, c = values[i - 1 : i + 2]
        curve = a - 2 * b + c
        if curve < 0:
            return i + 0.5 * (a - c) / curve
    return float(i)


def _global_search(audio: np.ndarray, onsets: np.ndarray, weights: np.ndarray) -> tuple[float, float]:
    length = int((onsets.max() * SCALES[-1] + 1) * RATE)
    size = 1 << int(np.ceil(np.log2(len(audio) + length)))
    spectrum = np.fft.rfft(audio - audio.mean(), size)
    best = (-np.inf, 1.0, 0.0)
    for scale in SCALES:
        midi = _midi_envelope(onsets * scale, weights, length)
        midi[: int((onsets.max() * scale + 0.5) * RATE)] -= midi.mean()
        corr = np.fft.irfft(spectrum * np.conj(np.fft.rfft(midi, size)), size)
        score = corr.max() / (np.linalg.norm(midi) + 1e-12)
        if score > best[0]:
            index = int(np.argmax(corr))
            around = corr.take(np.arange(index - 1, index + 2), mode="wrap")
            lag = index + _peak(around) - 1
            if lag > size / 2:
                lag -= size
            # audio index `lag` holds MIDI time 0
            best = (score, float(scale), lag / RATE + float(_envelope_times(1)[0]))
    return best[1], best[2]


def _window_lag(
    audio: np.ndarray, times: np.ndarray, onsets: np.ndarray, weights: np.ndarray, start: float, end: float
) -> tuple[float, float]:
    """Best correlation and lag (seconds) for the onsets expected between start and end."""
    grid = np.arange(start, end, 1 / RATE)
    lags = np.arange(-SEARCH, SEARCH + 1e-9, 1 / RATE)
    near = (onsets > start - 1) & (onsets < end + 1)
    origin = start - 1
    midi = _midi_envelope(onsets[near] - origin, weights[near], int((end - origin + 1) * RATE))
    expected = np.interp(grid - origin, np.arange(len(midi)) / RATE, midi)
    expected = expected - expected.mean()
    scores = np.zeros(len(lags))
    for i, lag in enumerate(lags):
        heard = np.interp(grid + lag, times, audio, left=0, right=0)
        heard = heard - heard.mean()
        norm = np.linalg.norm(heard) * np.linalg.norm(expected)
        scores[i] = heard @ expected / norm if norm > 0 else 0.0
    index = _peak(scores)
    return float(scores.max()), float(lags[0] + index / RATE)


def estimate_alignment(samples: np.ndarray, notes: Sequence[Note]) -> AudioAlignment:
    """Estimate offset and drift of mono audio (at SAMPLE_RATE) against the notes."""
    if len(notes) < 8:
        raise AlignmentError("hay muy pocas notas para alinear el audio")
    audio = onset_envelope(samples)
    if not audio.any():
        raise AlignmentError("el audio no tiene ataques (¿está en silencio?)")
    times = _envelope_times(len(audio))
    onsets = np.array([n.onset for n in notes])
    weights = np.array([max(n.velocity, 1) / 127 for n in notes]) ** 0.5

    scale, offset = _global_search(audio, onsets, weights)

    first, last = onsets.min(), onsets.max()
    count = max(3, round((last - first) / WINDOW_SECONDS))
    edges = np.linspace(first - 0.2, last + 0.2, count + 1)
    predicted = onsets * scale + offset
    spans, correlations, lags = [], [], []
    for start, end in zip(edges[:-1], edges[1:]):
        if np.count_nonzero((onsets >= start) & (onsets < end)) < 4:
            continue
        corr, lag = _window_lag(
            audio, times, predicted, weights, start * scale + offset, end * scale + offset
        )
        spans.append((float(start), float(end)))
        correlations.append(corr)
        lags.append(lag)
    if len(spans) < 2:
        raise AlignmentError("no hay suficientes ventanas con notas para comprobar la alineación")

    centers = np.array([(a + b) / 2 for a, b in spans])
    lags_a, corr_a = np.array(lags), np.array(correlations)
    slope, shift = np.polyfit(centers, lags_a, 1, w=np.maximum(corr_a, 0.01))
    offset, scale = offset + shift, scale + slope
    residuals = lags_a - (slope * centers + shift)
    confidence = float(np.median(corr_a))
    spread = float(np.sqrt(np.mean(residuals**2)))
    windows = tuple(
        Window(a, b, c, float(r)) for (a, b), c, r in zip(spans, correlations, residuals)
    )

    summary = f"confianza {confidence:.2f}, residuo {spread * 1000:.0f} ms"
    if confidence < MIN_CONFIDENCE or spread > MAX_RESIDUAL:
        raise AlignmentError(
            f"el audio no parece la misma toma que el MIDI ({summary}); "
            "usa la grabación correcta o fija el desfase con --audio-offset"
        )
    warnings = []
    if confidence < WARN_CONFIDENCE:
        warnings.append(f"alineación poco confiable ({summary})")
    if np.abs(residuals).max() > WARN_RESIDUAL:
        warnings.append(f"alguna ventana se desvía {np.abs(residuals).max() * 1000:.0f} ms")
    if abs(scale - 1) > WARN_SCALE:
        warnings.append(f"el tempo difiere {(scale - 1) * 100:+.2f}% entre audio y MIDI")
    return AudioAlignment(float(offset), float(scale), confidence, windows, tuple(warnings))
