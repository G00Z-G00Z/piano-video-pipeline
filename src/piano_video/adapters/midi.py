"""Read the performance and write the MIDI file the note renderer loads."""

from collections.abc import Sequence
from pathlib import Path

import mido

from piano_video.domain.notes import Note, Pedal

SUSTAIN = 64
TICKS_PER_BEAT, TEMPO = 5000, 500_000  # 10 000 ticks per second


def read_midi(path: Path) -> tuple[list[Note], list[Pedal]]:
    """Notes (key down to key up) and sustain pedal changes, in seconds."""
    notes: list[Note] = []
    pedals: list[Pedal] = []
    held: dict[tuple[int, int], list[tuple[float, int]]] = {}
    time = 0.0
    try:
        midi = mido.MidiFile(path)
        for message in midi:  # merged tracks, with delta times already in seconds
            time += message.time
            if message.type == "note_on" and message.velocity > 0:
                held.setdefault((message.channel, message.note), []).append((time, message.velocity))
            elif message.type in ("note_on", "note_off"):
                pressed = held.get((message.channel, message.note))
                if pressed:
                    onset, velocity = pressed.pop(0)
                    notes.append(Note(onset, time - onset, message.note, velocity, message.channel))
            elif message.type == "control_change" and message.control == SUSTAIN:
                pedals.append(Pedal(time, message.value))
    except (EOFError, IndexError, KeyError, TypeError, ValueError, OSError) as error:
        # mido raises a bare EOFError for empty or cut files
        reason = str(error) or ("el archivo está vacío o cortado" if isinstance(error, EOFError) else repr(error))
        raise ValueError(f"no se pudo leer el MIDI {path}: {reason}") from error
    return sorted(notes, key=lambda n: (n.onset, n.pitch)), pedals


def write_midi(path: Path, notes: Sequence[Note], pedals: Sequence[Pedal]) -> None:
    """One track; the channel of each note says which hand it is."""

    def ticks(seconds: float) -> int:
        return round(mido.second2tick(seconds, TICKS_PER_BEAT, TEMPO))

    events = []  # (tick, order, message): at one tick releases go before strikes
    for note in notes:
        start = ticks(note.onset)
        common = {"channel": note.channel, "note": note.pitch}
        events.append((start, 2, mido.Message("note_on", velocity=note.velocity, **common)))
        events.append((max(start + 1, ticks(note.onset + note.duration)), 0, mido.Message("note_off", **common)))
    for pedal in pedals:
        events.append((ticks(pedal.time), 1, mido.Message("control_change", control=SUSTAIN, value=pedal.value)))

    midi = mido.MidiFile(ticks_per_beat=TICKS_PER_BEAT)
    track = midi.add_track()
    track.append(mido.MetaMessage("set_tempo", tempo=TEMPO, time=0))
    last = 0
    for tick, _, message in sorted(events, key=lambda e: e[:2]):
        track.append(message.copy(time=tick - last))
        last = tick
    midi.save(path)
