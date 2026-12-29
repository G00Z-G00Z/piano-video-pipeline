"""Command line entry point."""

import argparse
import json
import sys
from pathlib import Path

from piano_video.config import VIDEO_MODES, ConfigError, load_piece, missing_files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="piano-video")
    parser.add_argument(
        "--config", type=Path, default=Path("config/pipeline.toml"),
        help="valores por defecto del canal",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="revisa la configuración")
    validate.add_argument("piece", type=Path)
    validate.add_argument("--files", action="store_true", help="exige los archivos")
    show = commands.add_parser("show", help="imprime la configuración combinada")
    show.add_argument("piece", type=Path)
    render = commands.add_parser("render", help="genera el video")
    render.add_argument("piece", type=Path)
    render.add_argument("--output", type=Path, help="carpeta de salida (output/<pieza>)")
    render.add_argument("--mode", choices=VIDEO_MODES, help="sobrescribe video.mode")
    render.add_argument(
        "--audio", metavar="synth|ARCHIVO", help="sintetiza el MIDI o usa este audio (mp3, wav...)"
    )
    render.add_argument(
        "--audio-offset", type=float, metavar="SEGUNDOS",
        help="segundo del audio donde cae el segundo 0 del MIDI (sin estimarlo)",
    )
    preview = commands.add_parser("preview", help="guarda un cuadro como PNG (output/<pieza>/preview.png)")
    preview.add_argument("piece", type=Path)
    preview.add_argument("--at", type=float, required=True, metavar="SEGUNDOS", help="segundo del video")
    preview.add_argument("--output", type=Path, help="carpeta de salida (output/<pieza>)")
    preview.add_argument("--mode", choices=VIDEO_MODES, help="sobrescribe video.mode")
    args = parser.parse_args(argv)

    overrides = _overrides(args)
    try:
        piece = load_piece(args.piece, args.config, overrides)
    except ConfigError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if getattr(args, "audio_offset", None) is not None and piece.settings["audio"]["source"] != "file":
        print("error: --audio-offset solo aplica con un archivo de audio (--audio ARCHIVO)", file=sys.stderr)
        return 1

    if args.command == "show":
        print(json.dumps(piece.settings, indent=2, ensure_ascii=False, default=str))
        return 0

    if args.command in ("render", "preview"):
        return _render(piece, args.output, getattr(args, "at", None))

    if args.files:
        missing = missing_files(piece)
        for path in missing:
            print(f"error: falta el archivo {path}", file=sys.stderr)
        if missing:
            return 1
    print(f"ok: {piece.settings['piece']['title']}")
    return 0


def _overrides(args: argparse.Namespace) -> dict:
    overrides: dict = {}
    if getattr(args, "mode", None):
        overrides["video"] = {"mode": args.mode}
    audio: dict = {}
    source = getattr(args, "audio", None)
    if source == "synth":
        audio["source"] = "synth"
    elif source:
        # paths typed on the command line are relative to the current directory
        audio.update(source="file", file=str(Path(source).resolve()))
    if getattr(args, "audio_offset", None) is not None:
        audio["offset"] = args.audio_offset
    if audio:
        overrides["audio"] = audio
    return overrides


def _render(piece, output: Path | None, at: float | None = None) -> int:
    missing = missing_files(piece)
    for path in missing:
        print(f"error: falta el archivo {path}", file=sys.stderr)
    if missing:
        return 1
    from piano_video.render import render

    target = output or Path("output") / piece.directory.resolve().name
    try:
        path = render(piece, target, at=at)
    except (RuntimeError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"ok: {path}")
    return 0
