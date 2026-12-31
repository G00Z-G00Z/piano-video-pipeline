"""Command line entry point and composition root."""

import dataclasses
import json
import os
import signal
import sys
import traceback
from contextlib import redirect_stdout
from pathlib import Path

from piano_video import arguments
from piano_video.adapters import ffmpeg, fluidsynth
from piano_video.adapters.ass import write_ass, write_cover_ass
from piano_video.adapters.container import mounted_paths
from piano_video.adapters.fonts import is_installed
from piano_video.adapters.midi import read_midi
from piano_video.adapters.midivisualizer import MidiVisualizer
from piano_video.adapters.score import match_hands
from piano_video.adapters.toml_config import load_piece, missing_files
from piano_video.application.check import check_piece
from piano_video.application.ports import Tools
from piano_video.application.render import RenderPiece
from piano_video.domain.alignment import SAMPLE_RATE
from piano_video.domain.errors import ConfigError, MissingFile
from piano_video.domain.output import is_persisted
from piano_video.domain.settings import Piece

OK, FAILED, BAD_INPUT, INTERRUPTED = 0, 1, 2, 130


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
    write_cover = staticmethod(write_cover_ass)


class _Compositor:
    check = staticmethod(ffmpeg.check_encoder)
    video = staticmethod(ffmpeg.compose_video)
    still = staticmethod(ffmpeg.compose_still)
    thumbnail = staticmethod(ffmpeg.compose_thumbnail)


def _tools() -> Tools:
    # set by the launcher or compose.gpu-*.yaml; unset or empty draws by software
    visualizer = MidiVisualizer(vgl_device=os.environ.get("PIANO_VIDEO_VGL_DEVICE") or None)
    return Tools(_Midi(), _Audio(), _Matcher(), visualizer, _Text(), _Compositor())


def _factory_settings() -> Path:
    """The image says where they are; in a clone they are next to the sources."""
    configured = os.environ.get("PIANO_VIDEO_DEFAULTS")
    return Path(configured) if configured else Path(__file__).resolve().parents[2] / "config" / "pipeline.toml"


def _absolute(path: Path | str) -> Path:
    """Absolute but not resolved: a linked folder keeps the name the user typed."""
    return Path(os.path.abspath(path))


def _mount_hint(path: Path) -> str:
    """Under the installed command, a file can be missing only because it was not mounted."""
    if not os.environ.get("PIANO_VIDEO_LAUNCHER") or is_persisted(_absolute(path), mounted_paths()):
        return ""
    return " (si existe en tu equipo, está fuera de las carpetas montadas: agrega --mount CARPETA)"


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
    if os.environ.get("PIANO_VIDEO_LAUNCHER"):
        return f"sin permiso para escribir en {path}: revisa que la carpeta sea tuya o elige otra con --output"
    return (
        f"sin permiso para escribir en {path}. Antes de `docker compose run` ejecuta "
        "`export HOST_UID=$(id -u) HOST_GID=$(id -g)` y revisa que output/ sea tuya "
        "(si la creó root: `sudo chown -R $(id -u):$(id -g) output`)"
    )


def _check(piece: Piece) -> list[str]:
    try:
        return check_piece(piece, _Midi())
    except (ValueError, OSError) as error:
        raise ConfigError(str(error)) from error


def _require(missing: list[Path]) -> None:
    if missing:
        raise ConfigError("\n".join(f"falta el archivo {path}{_mount_hint(path)}" for path in missing))


def _render(piece: Piece, args, warnings: list[str]) -> dict:
    target = _absolute(args.output or Path("output") / piece.directory.name)
    thumbnail_only = args.command == "thumbnail"
    # a thumbnail only needs the performance, not its audio
    missing = missing_files(piece)
    _require([path for path in missing if path == piece.midi] if thumbnail_only else missing)
    if message := _discarded(target):
        raise ConfigError(message)
    # found out now rather than after minutes of rendering
    existing = next(path for path in (target.resolve(), *target.resolve().parents) if path.exists())
    if not existing.is_dir():
        raise ConfigError(f"--output debe ser una carpeta y {existing} es un archivo")
    if not os.access(existing, os.W_OK):
        raise ConfigError(_unwritable(target))
    for message in _check(piece):
        warnings.append(message)
        print(f"AVISO: {message}", file=sys.stderr)
    try:
        use_case = RenderPiece(_tools(), warnings=warnings)
        if thumbnail_only:
            result = use_case.thumbnail(piece, target)
        else:
            result = use_case(piece, target, at=getattr(args, "at", None))
    except PermissionError as error:
        raise ConfigError(_unwritable(error.filename or target)) from error
    report = {
        "output": str(result.path),
        "duration": None if result.duration is None else round(result.duration, 3),
    }
    if result.thumbnail:
        report["thumbnail"] = str(result.thumbnail)
    return report


def _run(args, warnings: list[str]) -> dict:
    """Do the command; returns what the JSON report says about it."""

    def warn(message: str) -> None:
        warnings.append(message)
        print(f"AVISO: {message}", file=sys.stderr)

    if getattr(args, "gpu", None) and not os.environ.get("PIANO_VIDEO_VGL_DEVICE"):
        raise ConfigError(
            "--gpu solo funciona con el comando instalado; con Docker Compose usa compose.gpu-*.yaml (docs/uso.md)"
        )
    try:
        piece = load_piece(
            _absolute(args.piece), _factory_settings(), config=args.config,
            overrides=arguments.overrides(args), narration=args.narration,
        )
    except MissingFile as error:
        raise ConfigError(f"{error}{_mount_hint(error.path)}") from error
    if args.audio_offset is not None and piece.audio.source != "file":
        raise ConfigError("--audio-offset solo aplica con un archivo de audio (--audio ARCHIVO)")

    report = {
        "output": None, "duration": None,
        "title": piece.title, "composer": piece.composer, "pianist": piece.pianist,
    }
    if args.command == "show":
        settings = json.loads(json.dumps(dataclasses.asdict(piece), default=str))
        if args.json:
            return {**report, "settings": settings}
        print(json.dumps(settings, indent=2, ensure_ascii=False))
        return report

    font = piece.style.text.font
    if not is_installed(font):
        warn(f"style.text.font: la fuente {font!r} no está instalada; se usará otra")

    if args.command == "validate":
        if args.files:
            _require(missing_files(piece))
        for message in _check(piece):
            warn(message)
        missing = missing_files(piece)
        for path in missing:
            warn(f"no se revisó {path}: no existe (--files lo exige){_mount_hint(path)}")
        print(f"ok: {piece.title}" + (" (sin revisar la grabación)" if missing else ""))
        return report

    report.update(_render(piece, args, warnings))
    print(f"ok: {report['output']}")
    return report


def _interrupt(signum, frame):
    # a second signal must not break the cleanup of the first
    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, signal.SIG_IGN)
    raise KeyboardInterrupt


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
        signal.signal(signal.SIGINT, _interrupt)
        signal.signal(signal.SIGTERM, _interrupt)
    as_json, verbose = "--json" in argv, "--verbose" in argv
    command = next((word for word in argv if not word.startswith("-")), None)
    stdout = sys.stdout
    warnings: list[str] = []
    report: dict = {}
    code, error, trace = OK, None, None
    try:
        args = arguments.build_parser().parse_args(argv)
        # with --json, stdout carries the report and nothing else
        with redirect_stdout(sys.stderr if args.json else stdout):
            report = _run(args, warnings)
    except (arguments.UsageError, ConfigError) as problem:
        code, error, trace = BAD_INPUT, str(problem), traceback.format_exc()
    except KeyboardInterrupt:
        code, error = INTERRUPTED, "interrumpido; el video anterior, si había, queda intacto"
    except (RuntimeError, ValueError, OSError) as problem:
        code, error, trace = FAILED, str(problem), traceback.format_exc()
    except Exception as problem:
        code, trace = FAILED, traceback.format_exc()
        error = f"error inesperado: {type(problem).__name__}: {problem} (usa --verbose)"

    if error is not None:
        if verbose and trace:
            print(trace, file=sys.stderr, end="")
        for line in error.splitlines():
            print(f"error: {line}", file=sys.stderr)
    if as_json:
        body = {"ok": code == OK, "command": command, **report}
        if error is not None:
            body["error"] = error
        body["warnings"] = warnings
        print(json.dumps(body, ensure_ascii=False), file=stdout)
    return code
