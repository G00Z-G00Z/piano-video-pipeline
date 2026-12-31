"""Optional GPU drawing: VirtualGL gives the OpenGL program under Xvfb a real GPU.

The device is VirtualGL's: `egl` (NVIDIA) or a DRI card such as `/dev/dri/card1`.
Without one, nothing changes and Mesa draws by software.
"""

import re
from collections.abc import Mapping

# the image sets these to force software drawing
_SOFTWARE_VARIABLES = ("LIBGL_ALWAYS_SOFTWARE", "GALLIUM_DRIVER")
_SOFTWARE_RENDERERS = ("llvmpipe", "softpipe", "swrast", "software rasterizer")


def wrap(command: list[str], device: str | None) -> list[str]:
    return ["vglrun", "-d", device, *command] if device else command


def environment(env: Mapping[str, str], device: str | None) -> dict[str, str]:
    return {key: value for key, value in env.items() if not device or key not in _SOFTWARE_VARIABLES}


def gpu_renderer(glxinfo: str) -> str:
    """The renderer named by `glxinfo -B`; RuntimeError when it is not a GPU."""
    match = re.search(r"^OpenGL renderer string: (.+)$", glxinfo, re.MULTILINE)
    renderer = match[1].strip() if match else None
    if renderer is None or any(name in renderer.lower() for name in _SOFTWARE_RENDERERS):
        raise RuntimeError(
            f"se pidió dibujar con GPU pero OpenGL usa {renderer or 'un renderizador desconocido'}; "
            "revisa la configuración (docs/uso.md) o no pidas GPU (--gpu, o compose.gpu-*.yaml en COMPOSE_FILE)"
        )
    return renderer
