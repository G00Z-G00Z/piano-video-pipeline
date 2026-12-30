"""Match the score to the performance with Parangonar to know which hand played what."""

import re
import tempfile
from collections.abc import Sequence
from pathlib import Path

from piano_video.domain.notes import Note

TOLERANCE = 0.02  # seconds between this reader's onset and partitura's


def add_note_ids(xml: str) -> str:
    """Give every <note> a unique id, which the matcher requires."""
    counter = iter(range(1, 1_000_000))
    return re.sub(r"<note(?=[\s>/])(?![^>]*\sid=)", lambda _: f'<note id="n{next(counter)}"', xml)


def match_hands(score: Path, midi: Path, notes: Sequence[Note], log=print) -> dict[int, str]:
    """Hand ("left" for the lower staff) of each note matched to the score, by index in `notes`."""
    import parangonar
    import partitura
    from partitura.score import unfold_part_maximal

    with tempfile.TemporaryDirectory() as tmp:
        tagged = Path(tmp) / "score.musicxml"
        tagged.write_text(add_note_ids(score.read_text(encoding="utf-8")), encoding="utf-8")
        try:
            parts = partitura.load_musicxml(str(tagged)).parts
        except Exception as error:  # a broken file raises whatever the XML parser raises
            raise ValueError(f"no se pudo leer la partitura: {error}") from error
    if len(parts) != 1:
        raise ValueError(
            f"la partitura tiene {len(parts)} partes; se admite una sola parte de piano con dos pentagramas"
        )
    score_notes = unfold_part_maximal(parts[0]).note_array(include_staff=True)
    played = partitura.load_performance_midi(str(midi)).note_array()
    if len(set(score_notes["id"])) != len(score_notes):
        raise ValueError("las notas de la partitura necesitan id únicos")

    staff = dict(zip(score_notes["id"], score_notes["staff"]))
    by_id = {n["id"]: (float(n["onset_sec"]), int(n["pitch"])) for n in played}
    matches = [m for m in parangonar.AutomaticNoteMatcher()(score_notes, played) if m["label"] == "match"]

    free: dict[int, list[int]] = {}
    for index, note in enumerate(notes):
        free.setdefault(note.pitch, []).append(index)
    hands: dict[int, str] = {}
    for match in sorted(matches, key=lambda m: by_id[m["performance_id"]]):
        onset, pitch = by_id[match["performance_id"]]
        candidates = free.get(pitch, [])
        if not candidates:
            continue
        index = min(candidates, key=lambda i: abs(notes[i].onset - onset))
        if abs(notes[index].onset - onset) <= TOLERANCE:
            candidates.remove(index)
            hands[index] = "left" if staff[match["score_id"]] == 2 else "right"
    log(
        f"partitura: {len(hands)} de {len(notes)} notas tocadas emparejadas; "
        f"la partitura desplegada tiene {len(score_notes)}"
    )
    return hands
