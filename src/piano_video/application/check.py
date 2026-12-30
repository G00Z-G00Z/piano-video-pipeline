"""Find before rendering what would only fail, or surprise, during the render."""

from piano_video.application.ports import Midi
from piano_video.domain.overlay import build_overlay
from piano_video.domain.settings import Piece
from piano_video.domain.timeline import fall_seconds, intro_warning


def check_piece(piece: Piece, midi: Midi) -> list[str]:
    """Raise ValueError for what cannot be rendered; return the warnings.

    Without the recording, cards are checked against their full configured width.
    """
    notes = []
    if piece.midi.is_file():
        notes, _ = midi.read(piece.midi)
        if not notes:
            raise ValueError(f"{piece.midi} no tiene notas")
    style = piece.style
    keyboard = style.visualizer["keyboard-size"]
    build_overlay(
        notes, piece.video, style.text, style.card, piece.title, piece.composer, piece.pianist, piece.cards,
        0.0, 0.0, keyboard, (style.visualizer["min-key"], style.visualizer["max-key"]),
    )
    warning = intro_warning(piece.cards, fall_seconds(keyboard, style.visualizer["time-scale"]))
    return [warning] if warning else []
