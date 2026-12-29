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
    args = parser.parse_args(argv)

    overrides = {"video": {"mode": args.mode}} if getattr(args, "mode", None) else None
    try:
        piece = load_piece(args.piece, args.config, overrides)
    except ConfigError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if args.command == "show":
        print(json.dumps(piece.settings, indent=2, ensure_ascii=False, default=str))
        return 0

    if args.command == "render":
        return _render(piece, args.output)

    if args.files:
        missing = missing_files(piece)
        for path in missing:
            print(f"error: falta el archivo {path}", file=sys.stderr)
        if missing:
            return 1
    print(f"ok: {piece.settings['piece']['title']}")
    return 0


def _render(piece, output: Path | None) -> int:
    missing = missing_files(piece)
    for path in missing:
        print(f"error: falta el archivo {path}", file=sys.stderr)
    if missing:
        return 1
    from piano_video.render import render

    target = output or Path("output") / piece.directory.resolve().name
    try:
        path = render(piece, target)
    except (RuntimeError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"ok: {path}")
    return 0
