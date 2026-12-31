"""The `piano-video` command on your computer."""

import argparse
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from piano_video_launcher import __version__, command, host
from piano_video_launcher.errors import LauncherError

PUBLISHED_IMAGE = "g00zg00z/piano-video"
REPOSITORY = f"https://github.com/G00Z-G00Z/piano-video-pipeline.git#v{__version__}"

HELP = """uso: piano-video COMANDO ...

Genera el video de una pieza de piano (una por llamada). No sube nada.

  setup [--gpu nvidia|intel] [--source RUTA_O_URL]   descarga la imagen de Docker (una vez)
  render PIEZA [opciones]                            genera ./output/<pieza>/<pieza>.mp4 y .jpg
  preview PIEZA --at SEGUNDOS [opciones]             guarda un cuadro como PNG
  thumbnail PIEZA [opciones]                         genera solo la miniatura <pieza>.jpg
  validate PIEZA [--files] [opciones]                revisa la configuración
  show PIEZA [opciones]                              imprime la configuración final
  --version

`piano-video render --help` lista todas las opciones.
"""


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):
        raise LauncherError(f"argumentos de setup: {message} (ver `piano-video --help`)")


def _pull(image: str, gpu: str | None) -> None:
    """Download the published image and give it the local name."""
    published = f"{PUBLISHED_IMAGE}:{__version__}{'-gpu' if gpu else ''}"
    print(f"descargando {published}", flush=True)
    for docker_command in (["docker", "pull", published], ["docker", "tag", published, image]):
        if subprocess.run(docker_command).returncode != 0:
            raise LauncherError(
                f"no se pudo descargar {published} (el motivo está arriba); "
                f"puedes construirla con `piano-video setup{f' --gpu {gpu}' if gpu else ''} --source {REPOSITORY}`",
                code=1,
            )


def _build(image: str, gpu: str | None, source: str) -> None:
    print(f"construyendo {image} desde {source} (la primera vez tarda varios minutos)", flush=True)
    build = ["docker", "build", "--target", "gpu" if gpu else "runtime", "--tag", image, source]
    if subprocess.run(build, env={**os.environ, "DOCKER_BUILDKIT": "1"}).returncode != 0:
        raise LauncherError("falló la construcción de la imagen (el motivo está arriba)", code=1)


def setup(args: list[str]) -> int:
    parser = _Parser(prog="piano-video setup", add_help=False, allow_abbrev=False)
    parser.add_argument("--gpu", choices=("nvidia", "intel"))
    parser.add_argument("--source")
    options = parser.parse_args(args)

    source = options.source
    if source is not None:
        if os.path.isdir(source):
            source = os.path.abspath(source)
            if not os.path.isfile(os.path.join(source, "Dockerfile")):
                raise LauncherError(f"--source: {source} no tiene un Dockerfile")
        elif "://" not in source and not source.startswith("git@"):
            raise LauncherError(f"--source: no existe la carpeta {source}")

    host.check_docker()
    image = command.image_name(options.gpu)
    if source is None:
        _pull(image, options.gpu)
    else:
        _build(image, options.gpu, source)
    built = host.image_version(image)
    if built != __version__:
        print(
            f"AVISO: la imagen es de la versión {built or 'desconocida'} y este comando es {__version__}; "
            "actualízalo con `uv tool upgrade piano-video` y repite setup",
            file=sys.stderr,
        )
    print(f"ok: {image}")
    return 0


def _wait(docker_command: list[str], capture: bool) -> tuple[int, str, bool]:
    """Run the container, forwarding the signals; (exit code, captured stdout, interrupted)."""
    received = []
    # its own session, so each signal reaches Docker once, through us
    process = subprocess.Popen(
        docker_command, stdout=subprocess.PIPE if capture else None, text=True, start_new_session=True
    )

    def forward(signum, frame):
        received.append(signum)
        process.send_signal(signal.SIGINT if signum == signal.SIGINT else signal.SIGTERM)

    previous = {name: signal.signal(name, forward) for name in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    try:
        stdout, _ = process.communicate()
    finally:
        for name, handler in previous.items():
            signal.signal(name, handler)
    return process.returncode, stdout or "", bool(received)


def run(name: str, args: list[str]) -> int:
    cwd = Path.cwd()
    host.check_docker()
    invocation = command.plan(name, args, cwd)
    image = command.image_name(invocation.gpu)
    if not host.has_image(image):
        setup_command = "piano-video setup" + (f" --gpu {invocation.gpu}" if invocation.gpu else "")
        raise LauncherError(f"falta la imagen {image}; créala con `{setup_command}`")
    gpu_args = host.gpu_args(invocation.gpu) if invocation.mounts else []
    if invocation.output is not None:
        try:
            invocation.output.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise LauncherError(f"no se pudo crear {invocation.output}: {error.strerror}") from None

    user = f"{os.getuid()}:{os.getgid()}"
    code, stdout, interrupted = _wait(
        command.docker_run(invocation, cwd, user, gpu_args), capture="--json" in args
    )
    print(stdout, end="", flush=True)
    # the image reports its own errors; these are the ones it could not
    if code in (0, 1, 2, 130) and (stdout or "--json" not in args or code == 0):
        return code
    if interrupted or code in (130, 143):
        raise LauncherError("interrumpido", code=130)
    if code == 125:
        raise LauncherError("Docker no pudo arrancar el contenedor (el motivo está arriba)")
    if code == 137:
        raise LauncherError("el contenedor se detuvo, quizá por falta de memoria (código 137)", code=1)
    raise LauncherError(f"el contenedor terminó sin respuesta (código {code})", code=1)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    name = argv[0] if argv else None
    try:
        if name in (None, "-h", "--help"):
            print(HELP, end="")
            return 0 if name else 2
        if name == "--version":
            print(f"piano-video {__version__}")
            return 0
        if name == "setup":
            if {"-h", "--help"} & set(argv):
                print(HELP, end="")
                return 0
            return setup(argv[1:])
        if name in command.COMMANDS:
            return run(name, argv[1:])
        raise LauncherError(f"comando desconocido: {name}; usa setup, {', '.join(command.COMMANDS)}")
    except LauncherError as error:
        code, message = error.code, str(error)
    except KeyboardInterrupt:
        code, message = 130, "interrumpido"
    except OSError as error:
        code, message = 1, str(error)
    print(f"error: {message}", file=sys.stderr)
    if "--json" in argv:
        print(json.dumps({"ok": False, "command": name, "error": message, "warnings": []}, ensure_ascii=False))
    return code
