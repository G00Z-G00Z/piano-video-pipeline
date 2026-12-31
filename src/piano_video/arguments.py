"""The command line of `specs/002-cli-instalable/contracts/cli.md`, as seen inside the image."""

import argparse
import re
from importlib.metadata import version
from pathlib import Path

from piano_video.adapters.toml_config import merge, parse_set
from piano_video.domain.settings import HAND_SPLITS

GPUS = ("nvidia", "intel")

_MESSAGES = (
    (r"the following arguments are required: (.+)", r"faltan argumentos: \1"),
    (r"unrecognized arguments: (.+)", r"argumentos desconocidos: \1"),
    (r"argument (\S+): expected one argument", r"\1 necesita un valor"),
    (r"argument (\S+): invalid choice: (.+) \(choose from (.+)\)", r"\1: valor no válido \2; opciones: \3"),
    (r"argument (\S+): invalid float value: (.+)", r"\1: se esperaba un número, no \2"),
    (r"argument (\S+): invalid int value: (.+)", r"\1: se esperaba un número entero, no \2"),
)


class UsageError(Exception):
    """The command line is wrong."""


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):
        for pattern, spanish in _MESSAGES:
            if re.fullmatch(pattern, message):
                message = re.sub(pattern, spanish, message)
                break
        raise UsageError(f"{message} (ver `{self.prog} --help`)")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="piano-video", description="Genera el video de una pieza de piano.", allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"piano-video {version('piano-video-pipeline')}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMANDO")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("piece", type=Path, metavar="PIEZA", help="carpeta de la pieza")
    common.add_argument("--config", type=Path, metavar="ARCHIVO", help="configuración de tu canal (TOML)")
    common.add_argument("--json", action="store_true", help="stdout es un solo objeto JSON")
    common.add_argument("--verbose", action="store_true", help="muestra el detalle de los errores")
    common.add_argument(
        "--mount", action="append", metavar="CARPETA", help="carpeta extra de solo lectura (comando instalado)"
    )
    common.add_argument("--title", help="título")
    common.add_argument("--composer", help="compositor")
    common.add_argument("--midi", metavar="ARCHIVO", help="MIDI de la interpretación")
    common.add_argument("--score", metavar="ARCHIVO", help="partitura MusicXML (decide las manos)")
    common.add_argument("--narration", type=Path, metavar="ARCHIVO", help="en lugar de PIEZA/narration.toml")
    common.add_argument("--pianist", metavar="NOMBRE", help='quién toca ("" = sin crédito)')
    common.add_argument("--audio", metavar="synth|ARCHIVO", help="sintetiza el MIDI o usa este audio")
    common.add_argument(
        "--audio-offset", type=float, metavar="SEGUNDOS",
        help="segundo del audio donde cae el segundo 0 del MIDI (sin estimarlo)",
    )
    common.add_argument("--background", metavar="ARCHIVO", help="imagen de fondo")
    common.add_argument("--speed", type=float, metavar="N", help="velocidad de caída (menor = más lento)")
    common.add_argument("--hands", choices=HAND_SPLITS, help="cómo separar las manos")
    common.add_argument("--left-color", metavar="#RRGGBB", help="color de la mano izquierda")
    common.add_argument("--right-color", metavar="#RRGGBB", help="color de la mano derecha")
    common.add_argument("--font", metavar="NOMBRE", help="tipografía del texto")
    common.add_argument("--width", type=int, help="ancho del video")
    common.add_argument("--height", type=int, help="alto del video")
    common.add_argument("--fps", type=int, help="cuadros por segundo")
    common.add_argument(
        "--set", action="append", default=[], metavar="CLAVE=VALOR", help="cualquier clave de TOML (repetible)"
    )

    def command(name: str, description: str) -> argparse.ArgumentParser:
        return commands.add_parser(
            name, parents=[common], help=description, description=description, allow_abbrev=False
        )

    validate = command("validate", "revisa la configuración")
    validate.add_argument("--files", action="store_true", help="exige la grabación (MIDI y audio)")
    command("show", "imprime la configuración final")
    render = command("render", "genera el video y la miniatura")
    preview = command("preview", "guarda un cuadro como PNG")
    preview.add_argument("--at", type=float, required=True, metavar="SEGUNDOS", help="segundo del video")
    thumbnail = command("thumbnail", "genera solo la miniatura (JPG)")
    for sub in (render, preview, thumbnail):
        sub.add_argument("--output", type=Path, metavar="CARPETA", help="carpeta de salida (./output/<pieza>)")
        sub.add_argument("--gpu", choices=GPUS, help="dibujar con GPU")
    return parser


def overrides(args: argparse.Namespace) -> dict:
    """The command line as the last settings layer; a named option wins over --set."""
    audio = {}
    if args.audio == "synth":
        audio = {"source": "synth"}
    elif args.audio is not None:
        audio = {"source": "file", "file": args.audio}
    tables = {
        "piece": {"title": args.title, "composer": args.composer, "midi": args.midi, "score": args.score},
        "channel": {"pianist": args.pianist},
        "audio": {**audio, "offset": args.audio_offset},
        "video": {"width": args.width, "height": args.height, "fps": args.fps},
        "style": {
            "background": args.background,
            "hands": {"split": args.hands, "left": args.left_color, "right": args.right_color},
            "text": {"font": args.font},
            "visualizer": {"time-scale": args.speed},
        },
    }

    def given(table: dict) -> dict:
        kept = {}
        for key, value in table.items():
            if isinstance(value, dict):
                value = given(value) or None
            if value is not None:
                kept[key] = value
        return kept

    return merge(parse_set(args.set), given(tables))
