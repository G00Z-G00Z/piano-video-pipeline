import wave

import numpy as np

from piano_video.audio import pad_wav


def test_pad_wav_adds_silence_and_keeps_the_whole_file(tmp_path):
    source, target = tmp_path / "a.wav", tmp_path / "b.wav"
    with wave.open(str(source), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(1000)
        handle.writeframes(np.full((1000, 2), 1000, dtype="<i2").tobytes())
    pad_wav(source, target, lead=0.5, duration=2.0)
    with wave.open(str(target), "rb") as handle:
        data = np.frombuffer(handle.readframes(handle.getnframes()), dtype="<i2")[::2]
    assert len(data) == 2000
    assert not data[:500].any() and not data[1500:].any()
    assert data[500] == 0 and data[1000] == 1000  # faded in, untouched in the middle
    assert data[1499] == 0  # faded out
