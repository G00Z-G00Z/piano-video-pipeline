"""Command line entry point."""

import argparse
import json
import sys
from pathlib import Path

from piano_video.config import ConfigError, load_piece, missing_files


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
    args = parser.parse_args(argv)

    try:
        piece = load_piece(args.piece, args.config)
    except ConfigError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if args.command == "show":
        print(json.dumps(piece.settings, indent=2, ensure_ascii=False, default=str))
        return 0

    if args.files:
        missing = missing_files(piece)
        for path in missing:
            print(f"error: falta el archivo {path}", file=sys.stderr)
        if missing:
            return 1
    print(f"ok: {piece.settings['piece']['title']}")
    return 0
