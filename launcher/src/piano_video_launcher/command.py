"""From the command line to the `docker run` arguments. Nothing here runs anything.

Folders are mounted at the same path inside and outside, so paths need no translation.
The image parses the arguments; this module only needs to know which of them are paths.
"""

import os
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from piano_video_launcher import __version__
from piano_video_launcher.errors import LauncherError

COMMANDS = ("render", "preview", "thumbnail", "validate", "show")
WRITING_COMMANDS = ("render", "preview", "thumbnail")

INPUT_OPTIONS = ("--config", "--midi", "--score", "--narration", "--background", "--audio")
VALUE_OPTIONS = INPUT_OPTIONS + (
    "--output", "--mount", "--set", "--gpu", "--at", "--title", "--composer", "--pianist", "--audio-offset",
    "--speed", "--hands", "--left-color", "--right-color", "--font", "--width", "--height", "--fps",
)
FLAGS = ("--json", "--verbose", "--files", "--help", "-h", "--version")
PATH_KEYS = ("style.background", "piece.midi", "piece.score", "audio.file", "audio.soundfont")

# mounting one of these over the container would hide what the image needs
RESERVED = ("/", "/tmp", "/usr", "/usr/share", "/etc", "/var", "/opt")
RESERVED_TREES = (
    "/app", "/bin", "/sbin", "/lib", "/lib64", "/usr/bin", "/usr/lib", "/usr/local", "/opt/venv",
    "/proc", "/sys", "/dev",
)


def image_name(gpu: str | None) -> str:
    return f"piano-video-pipeline{'-gpu' if gpu else ''}:{__version__}"


@dataclass
class Invocation:
    args: list[str]  # for the image, with every path absolute
    gpu: str | None = None
    output: Path | None = None
    mounts: dict[str, bool] = field(default_factory=dict)  # path -> writable

    def mount(self, path: Path | str, writable: bool = False) -> None:
        self.mounts[str(path)] = writable or self.mounts.get(str(path), False)


def _absolute(value: str, cwd: Path) -> Path:
    return Path(os.path.normpath(cwd / value))


def _reserved(path: Path) -> bool:
    return str(path) in RESERVED or any(path.is_relative_to(tree) for tree in RESERVED_TREES)


def _mount_folder(invocation: Invocation, folder: Path, writable: bool = False) -> None:
    if _reserved(folder):
        raise LauncherError(
            f"no se puede usar la carpeta {folder}: taparía archivos de la imagen. Usa una subcarpeta u otra carpeta"
        )
    invocation.mount(folder, writable)
    # a linked folder is also reachable by its real path, for the relative links inside it
    real = Path(os.path.realpath(folder))
    if real != folder and not _reserved(real):
        invocation.mount(real, writable)


def _mount_file(invocation: Invocation, file: Path) -> None:
    """Mount the folder of a file; only the file itself when the folder cannot be mounted."""
    for path in {file, Path(os.path.realpath(file))}:
        if not _reserved(path.parent):
            invocation.mount(path.parent)
        elif not _reserved(path):
            invocation.mount(path)
        else:
            raise LauncherError(f"no se puede usar {path}: taparía archivos de la imagen. Cópialo a otra carpeta")


def _split(args: Sequence[str]) -> tuple[list[tuple[str | None, str]], bool]:
    """(option, value) pairs; positionals have no option. False when the image will reject the line."""
    pairs: list[tuple[str | None, str]] = []
    words = iter(args)
    understood = True
    for word in words:
        name, equals, value = word.partition("=")
        if name.startswith("--") and name in VALUE_OPTIONS:
            if not equals:
                value = next(words, None)
                if value is None:
                    return pairs + [(None, word)], False
            pairs.append((name, value))
        elif word.startswith("-") and len(word) > 1:
            understood = understood and word in FLAGS
            pairs.append((word, ""))
        else:
            pairs.append((None, word))
    return pairs, understood


def _set_path(assignment: str, cwd: Path) -> tuple[str, Path | None]:
    """A `--set` of a path key, made absolute."""
    key, equals, value = assignment.partition("=")
    name = key.strip()
    if not equals or not (name in PATH_KEYS or name.startswith("style.visualizer.") and name.endswith("-path")):
        return assignment, None
    try:
        value = tomllib.loads(f"value = {value}")["value"]
    except (tomllib.TOMLDecodeError, KeyError):
        pass
    if not isinstance(value, str) or not value.strip():
        return assignment, None
    path = _absolute(value, cwd)
    return f"{name}={path}", path


def plan(command: str, args: Sequence[str], cwd: Path) -> Invocation:
    """What `piano-video COMMAND ARGS` mounts and passes to the image."""
    pairs, understood = _split(args)
    if not understood or any(option in ("--help", "-h") for option, _ in pairs):
        return Invocation([command, *args])  # the image explains; nothing needs mounting

    invocation = Invocation([command])
    if _reserved(cwd):
        raise LauncherError(f"no corras piano-video desde {cwd}: entra a una carpeta tuya")
    _mount_folder(invocation, cwd)

    piece = output = None
    for option, value in pairs:
        if option is None:
            if piece is None:
                piece = value = _absolute(value, cwd)
                if not piece.is_dir():
                    raise LauncherError(f"no existe la carpeta de la pieza {piece}")
        elif option in INPUT_OPTIONS and not (option == "--audio" and value == "synth"):
            path = value = _absolute(value, cwd)
            if not path.is_file():
                raise LauncherError(f"{option}: no existe el archivo {path}")
            _mount_file(invocation, path)
        elif option == "--set":
            value, path = _set_path(value, cwd)
            if path is not None:
                if not path.is_file():
                    raise LauncherError(f"--set {value}: no existe el archivo")
                _mount_file(invocation, path)
        elif option == "--mount":
            path = value = _absolute(value, cwd)
            if not path.is_dir():
                raise LauncherError(f"--mount: no existe la carpeta {path}")
            _mount_folder(invocation, path)
        elif option == "--output":
            output = value = _absolute(value, cwd)
        elif option == "--gpu":
            invocation.gpu = value if value in ("nvidia", "intel") else None

        if option is None:
            invocation.args.append(str(value))
        elif option in VALUE_OPTIONS:
            invocation.args += [option, str(value)]
        else:
            invocation.args.append(option)

    if piece is not None:
        _mount_folder(invocation, piece)
        for entry in piece.iterdir():
            if entry.is_symlink() and entry.is_file():
                _mount_file(invocation, entry)
        if command in WRITING_COMMANDS:
            invocation.output = output or cwd / "output" / piece.name
            if invocation.output.exists() and not invocation.output.is_dir():
                raise LauncherError(f"--output debe ser una carpeta y {invocation.output} es un archivo")
            _mount_folder(invocation, invocation.output, writable=True)
    return invocation


def _field(text: str) -> str:
    """One field of `--mount`, which Docker reads as CSV."""
    return '"' + text.replace('"', '""') + '"' if "," in text or '"' in text else text


def bind(path: str, writable: bool = False) -> list[str]:
    fields = ["type=bind", _field(f"source={path}"), _field(f"target={path}")]
    return ["--mount", ",".join(fields if writable else [*fields, "readonly"])]


def nvidia_args(driver_version: str, library: Path) -> list[str]:
    """The same as compose.gpu-nvidia.yaml; `library` is missing from some container toolkits."""
    return [
        "--gpus", "all",
        "--env", "PIANO_VIDEO_VGL_DEVICE=egl",
        "--env", "NVIDIA_DRIVER_CAPABILITIES=all",
        *bind(f"{library}.{driver_version}"),
    ]


def intel_args(card: str, video_gid: int, render_gid: int) -> list[str]:
    """The same as compose.gpu-intel.yaml."""
    return [
        "--device", "/dev/dri:/dev/dri",
        "--group-add", str(video_gid),
        "--group-add", str(render_gid),
        "--env", f"PIANO_VIDEO_VGL_DEVICE={card}",
    ]


def docker_run(invocation: Invocation, cwd: Path, user: str | None, gpu_args: Sequence[str] = ()) -> list[str]:
    command = ["docker", "run", "--rm", "--pull", "never"]
    if user:
        command += ["--user", user]  # the videos belong to whoever asked for them
    command += ["--env", "PIANO_VIDEO_LAUNCHER=1", "--env", "PYTHONUNBUFFERED=1"]
    for path, writable in sorted(invocation.mounts.items()):
        command += bind(path, writable)
    if invocation.mounts:
        command += ["--workdir", str(cwd)]
    return [*command, *gpu_args, image_name(invocation.gpu), *invocation.args]
