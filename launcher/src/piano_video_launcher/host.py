"""Ask this computer about Docker and its GPU."""

import grp
import re
import shutil
import subprocess
from pathlib import Path

from piano_video_launcher import command
from piano_video_launcher.errors import LauncherError

NVIDIA_LIBRARY = Path("/usr/lib/x86_64-linux-gnu/libnvidia-gpucomp.so")
DRM = Path("/sys/class/drm")


def _output(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True)


def check_docker() -> None:
    if shutil.which("docker") is None:
        raise LauncherError("falta Docker; instálalo: https://docs.docker.com/get-docker/")
    result = _output(["docker", "version", "--format", "{{.Server.Version}}"])
    if result.returncode == 0:
        return
    if "permission denied" in result.stderr.lower():
        raise LauncherError(
            "tu usuario no puede usar Docker: `sudo usermod -aG docker $USER` y vuelve a entrar a tu sesión"
        )
    raise LauncherError("Docker no responde; arráncalo (Docker Desktop o `sudo systemctl start docker`)")


def has_image(name: str) -> bool:
    return _output(["docker", "image", "inspect", name]).returncode == 0


def image_version(name: str) -> str:
    result = _output(["docker", "run", "--rm", "--pull", "never", name, "--version"])
    return result.stdout.strip().removeprefix("piano-video ")


def _group(name: str) -> int:
    try:
        return grp.getgrnam(name).gr_gid
    except KeyError:
        raise LauncherError(f"--gpu intel: este equipo no tiene el grupo {name}") from None


def _intel_card() -> str:
    for vendor in sorted(DRM.glob("card*/device/vendor")):
        card = vendor.parent.parent.name
        if re.fullmatch(r"card\d+", card) and vendor.read_text().strip() == "0x8086":
            return f"/dev/dri/{card}"
    raise LauncherError("--gpu intel: no se encontró una GPU Intel en /dev/dri")


def gpu_args(gpu: str | None) -> list[str]:
    if gpu == "intel":
        return command.intel_args(_intel_card(), _group("video"), _group("render"))
    if gpu != "nvidia":
        return []
    try:
        result = _output(["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"])
    except FileNotFoundError:
        raise LauncherError("--gpu nvidia: falta nvidia-smi (¿está instalado el driver de NVIDIA?)") from None
    version = result.stdout.strip().splitlines()[0].strip() if result.returncode == 0 and result.stdout.strip() else ""
    if not version:
        raise LauncherError("--gpu nvidia: nvidia-smi no dio la versión del driver")
    library = Path(f"{NVIDIA_LIBRARY}.{version}")
    if not library.is_file():
        raise LauncherError(f"--gpu nvidia: no existe {library} (hace falta un driver que la incluya)")
    return command.nvidia_args(version, NVIDIA_LIBRARY)
