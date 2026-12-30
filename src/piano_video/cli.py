"""Command line entry point and composition root."""

import argparse
import dataclasses
import json
import os
import sys
from pathlib import Path

from piano_video.adapters import ffmpeg, fluidsynth, youtube
from piano_video.adapters.ass import write_ass
from piano_video.adapters.container import mounted_paths
from piano_video.adapters.fonts import is_installed
from piano_video.adapters.midi import read_midi
from piano_video.adapters.midivisualizer import MidiVisualizer
from piano_video.adapters.score import match_hands
from piano_video.adapters.toml_config import load_piece, missing_files
from piano_video.adapters.upload_log import UploadLog
from piano_video.application.check import check_piece
from piano_video.application.ports import Tools
from piano_video.application.publish import PublishVideo
from piano_video.application.render import RenderPiece
from piano_video.domain.alignment import SAMPLE_RATE
from piano_video.domain.errors import ConfigError, PublishError
from piano_video.domain.output import is_persisted
from piano_video.domain.publishing import PRIVACY, build_metadata


class _Midi:
    read = staticmethod(read_midi)


class _Audio:
    synthesize = staticmethod(fluidsynth.synthesize)
    decode = staticmethod(ffmpeg.decode)
    seconds = staticmethod(ffmpeg.seconds)

    @staticmethod
    def samples(wav: Path):
        return ffmpeg.read_samples(wav, SAMPLE_RATE)


class _Matcher:
    match = staticmethod(match_hands)


class _Text:
    write = staticmethod(write_ass)


class _Compositor:
    video = staticmethod(ffmpeg.compose_video)
    still = staticmethod(ffmpeg.compose_still)


def _tools() -> Tools:
    # set by the compose.gpu-*.yaml files; unset or empty draws by software
    visualizer = MidiVisualizer(vgl_device=os.environ.get("PIANO_VIDEO_VGL_DEVICE") or None)
    return Tools(_Midi(), _Audio(), _Matcher(), visualizer, _Text(), _Compositor())


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="piano-video")
    parser.add_argument(
        "--config", type=Path, default=Path("config/pipeline.toml"), help="valores por defecto del canal"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="revisa la configuración")
    validate.add_argument("--files", action="store_true", help="exige la grabación (MIDI y audio)")
    show = commands.add_parser("show", help="imprime la configuración final")
    render = commands.add_parser("render", help="genera el video")
    preview = commands.add_parser("preview", help="guarda un cuadro como PNG (output/<pieza>/preview.png)")
    preview.add_argument("--at", type=float, required=True, metavar="SEGUNDOS", help="segundo del video")
    for command in (validate, show, render, preview):
        command.add_argument("piece", type=Path)
    for command in (render, preview):
        command.add_argument("--output", type=Path, help="carpeta de salida (output/<pieza>)")
        command.add_argument("--audio", metavar="synth|ARCHIVO", help="sintetiza el MIDI o usa este audio")
        command.add_argument(
            "--audio-offset", type=float, metavar="SEGUNDOS",
            help="segundo del audio donde cae el segundo 0 del MIDI (sin estimarlo)",
        )
    auth = commands.add_parser("auth", help="autoriza la subida a tu canal de YouTube")
    upload = commands.add_parser("upload", help="sube a YouTube el video ya generado")
    upload.add_argument("piece", type=Path)
    upload.add_argument("--video", type=Path, help="archivo a subir (output/<pieza>/<pieza>.mp4)")
    upload.add_argument("--output", type=Path, help="carpeta de salida (output/<pieza>)")
    upload.add_argument("--privacy", choices=PRIVACY, help="en lugar de publish.privacy")
    upload.add_argument("--dry-run", action="store_true", help="muestra lo que se subiría, sin conectarse")
    upload.add_argument("--again", action="store_true", help="sube aunque este archivo ya se haya subido")
    for command in (auth, upload):
        command.add_argument(
            "--secrets", type=Path, default=Path("secrets"), help="carpeta de client_secret.json y el token"
        )
    return parser


def _overrides(args: argparse.Namespace) -> dict:
    audio: dict = {}
    source = getattr(args, "audio", None)
    if source == "synth":
        audio["source"] = "synth"
    elif source:
        # paths typed on the command line are relative to the current directory
        audio.update(source="file", file=str(Path(source).resolve()))
    if getattr(args, "audio_offset", None) is not None:
        audio["offset"] = args.audio_offset
    overrides = {"audio": audio} if audio else {}
    if privacy := getattr(args, "privacy", None):
        overrides["publish"] = {"privacy": privacy}
    return overrides


def _fail(*messages: str) -> int:
    for message in messages:
        print(f"error: {message}", file=sys.stderr)
    return 1


def _warn(*messages: str) -> None:
    for message in messages:
        print(f"AVISO: {message}", file=sys.stderr)


def _discarded(target: Path) -> str | None:
    """In the Docker image, only mounted folders outlive the run."""
    if not os.environ.get("PIANO_VIDEO_CONTAINER") or is_persisted(target.resolve(), mounted_paths()):
        return None
    return (
        f"la carpeta de salida {target} está dentro del contenedor y el archivo se perdería al terminar. "
        f'Usa una carpeta dentro de output/ o monta la tuya: docker compose run -v "$PWD/videos:/videos" ... '
        "--output /videos"
    )


def _unwritable(path: Path | str) -> str:
    return (
        f"sin permiso para escribir en {path}. Antes de `docker compose run` ejecuta "
        "`export HOST_UID=$(id -u) HOST_GID=$(id -g)` y revisa que output/ sea tuya "
        "(si la creó root: `sudo chown -R $(id -u):$(id -g) output`)"
    )


def _metadata(piece):
    return build_metadata(piece.publish, piece.title, piece.composer, piece.pianist)


def _auth(secrets: Path) -> int:
    in_container = bool(os.environ.get("PIANO_VIDEO_CONTAINER"))
    if in_container and not is_persisted(secrets.resolve(), mounted_paths()):
        return _fail(
            "la carpeta de secretos no está montada y el permiso se perdería. "
            "Usa: docker compose run --rm --service-ports youtube auth"
        )
    # the address to open must show up right away, even without a terminal
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    try:
        token = youtube.authorize(secrets, bind_all=in_container)
    except PermissionError as error:
        return _fail(
            f"sin permiso para escribir en {error.filename or secrets}. Revisa que secrets/ sea tuya "
            "y que HOST_UID y HOST_GID en .env sean los tuyos"
        )
    except PublishError as error:
        return _fail(str(error))
    print(f"ok: permiso guardado en {token}")
    return 0


def _upload(piece, args) -> int:
    name = piece.directory.resolve().name
    target = args.output or Path("output") / name
    video = args.video or target / f"{name}.mp4"
    try:
        metadata = _metadata(piece)
        if args.dry_run:
            print(json.dumps(dataclasses.asdict(metadata), indent=2, ensure_ascii=False))
            print(f"video: {video}" + ("" if video.is_file() else " (todavía no existe)"))
            if piece.publish.thumbnail:
                print(f"miniatura: {piece.publish.thumbnail}")
            print("ok: simulación, no se subió nada")
            return 0
        # without the record the same video could be uploaded twice
        if message := _discarded(target):
            return _fail(message)
        existing = next(path for path in (target.resolve(), *target.resolve().parents) if path.exists())
        if not os.access(existing, os.W_OK):
            return _fail(_unwritable(target))
        publish = PublishVideo(
            lambda: youtube.YouTube.connect(args.secrets),
            UploadLog(target / "youtube.json"),
            warn=_warn,
        )
        url = publish(video, metadata, piece.publish.thumbnail, again=args.again)
    except (ConfigError, PublishError, OSError) as error:
        return _fail(str(error))
    print(f"ok: {url}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "auth":
        return _auth(args.secrets)
    overrides = _overrides(args)
    try:
        piece = load_piece(args.piece, args.config, overrides)
    except ConfigError as error:
        return _fail(str(error))
    if getattr(args, "audio_offset", None) is not None and piece.audio.source != "file":
        return _fail("--audio-offset solo aplica con un archivo de audio (--audio ARCHIVO)")

    if args.command == "show":
        print(json.dumps(dataclasses.asdict(piece), indent=2, ensure_ascii=False, default=str))
        return 0
    if args.command == "upload":
        return _upload(piece, args)

    font = piece.style.text.font
    if not is_installed(font):
        _warn(f"style.text.font: la fuente {font!r} no está instalada; se usará otra")

    missing = missing_files(piece)
    if args.command == "validate":
        if missing and args.files:
            return _fail(*(f"falta el archivo {path}" for path in missing))
        try:
            _metadata(piece)
            _warn(*check_piece(piece, _Midi()))
        except (ConfigError, ValueError, OSError) as error:
            return _fail(str(error))
        _warn(*(f"no se revisó {path}: no existe (--files lo exige)" for path in missing))
        print(f"ok: {piece.title}" + (" (sin revisar la grabación)" if missing else ""))
        return 0
    target = args.output or Path("output") / piece.directory.resolve().name
    if missing:
        return _fail(*(f"falta el archivo {path}" for path in missing))
    if message := _discarded(target):
        return _fail(message)
    # found out now rather than after minutes of rendering
    existing = next(path for path in (target.resolve(), *target.resolve().parents) if path.exists())
    if not os.access(existing, os.W_OK):
        return _fail(_unwritable(target))
    try:
        _warn(*check_piece(piece, _Midi()))
        path = RenderPiece(_tools())(piece, target, at=getattr(args, "at", None))
    except PermissionError as error:
        return _fail(_unwritable(error.filename or target))
    except (RuntimeError, ValueError, OSError) as error:
        return _fail(str(error))
    print(f"ok: {path}")
    return 0
