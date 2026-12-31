"""Count the notes each split mode puts in the wrong hand, against a score whose staves are right.

    uv run python tools/eval_hands.py piece/score.musicxml [--bpm 100]

The notes come from the score itself (staff 2 is the left hand), so no recording is needed.
"""

import argparse
from pathlib import Path

import partitura
from partitura.score import Tempo, unfold_part_maximal

from piano_video.domain.hands import assign_channels, smart_hands
from piano_video.domain.notes import LEFT, Note


def reference(score: Path, bpm: float | None) -> tuple[list[Note], list[str], float]:
    part = partitura.load_score(str(score)).parts[0]
    try:
        part = unfold_part_maximal(part)
    except AttributeError:  # partitura cannot unfold some Humdrum files; repeats count once
        print("aviso: no se pudieron desplegar las repeticiones")
    if bpm is None:
        bpm = next((t.bpm for t in part.iter_all(Tempo)), 100)
    seconds = 60 / bpm
    array = part.note_array(include_staff=True)
    rows = sorted(
        (float(n["onset_quarter"]) * seconds, int(n["pitch"]), float(n["duration_quarter"]) * seconds, int(n["staff"]))
        for n in array
    )
    notes = [Note(onset, duration, pitch, 64) for onset, pitch, duration, _ in rows]
    return notes, ["left" if staff == 2 else "right" for *_, staff in rows], bpm


def wrong(notes: list[Note], truth: list[str], known: dict[int, str]) -> int:
    final = assign_channels(notes, known)
    return sum(("left" if note.channel == LEFT else "right") != hand for note, hand in zip(final, truth))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("score", type=Path, help="partitura (MusicXML o Humdrum) de una parte con dos pentagramas")
    parser.add_argument("--bpm", type=float, help="negras por minuto, en lugar del tempo de la partitura")
    args = parser.parse_args()
    notes, truth, bpm = reference(args.score, args.bpm)
    print(f"{len(notes)} notas a {bpm:g} negras por minuto")
    for mode, known in (("pitch", {}), ("smart", smart_hands(notes))):
        errors = wrong(notes, truth, known)
        print(f"{mode}: {errors} en la mano equivocada ({errors / len(notes):.1%})")


if __name__ == "__main__":
    main()
