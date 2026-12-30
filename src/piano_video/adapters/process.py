"""Run external tools and turn their failures into readable errors."""

import shutil
import subprocess


def stderr_tail(stderr: bytes | str | None, lines: int = 10) -> str:
    """Last lines of a tool's output, for error messages."""
    if not stderr:
        return "sin salida de error"
    text = stderr.decode(errors="replace") if isinstance(stderr, bytes) else stderr
    return "\n".join(text.strip().splitlines()[-lines:])


def run(command: list[str], **kwargs) -> subprocess.CompletedProcess:
    tool = command[0]
    if shutil.which(tool) is None:
        raise RuntimeError(f"falta {tool} (usa el contenedor de Docker)")
    try:
        return subprocess.run(command, check=True, capture_output=True, **kwargs)
    except subprocess.CalledProcessError as error:
        output = error.stderr or error.stdout
        raise RuntimeError(f"{tool} falló (código {error.returncode}): {stderr_tail(output)}") from error
