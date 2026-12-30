import pytest

from piano_video.adapters import virtualgl


def test_without_a_device_the_command_and_environment_are_untouched():
    env = {"LIBGL_ALWAYS_SOFTWARE": "1"}
    assert virtualgl.wrap(["MIDIVisualizer", "--x"], None) == ["MIDIVisualizer", "--x"]
    assert virtualgl.environment(env, None) == env


@pytest.mark.parametrize("device", ["egl", "/dev/dri/card1"])
def test_a_device_runs_the_command_through_vglrun_without_software_opengl(device):
    env = {"LIBGL_ALWAYS_SOFTWARE": "1", "GALLIUM_DRIVER": "llvmpipe", "HOME": "/tmp"}
    assert virtualgl.wrap(["glxinfo"], device) == ["vglrun", "-d", device, "glxinfo"]
    assert virtualgl.environment(env, device) == {"HOME": "/tmp"}


def glxinfo(renderer):
    return f"name of display: :99\nOpenGL vendor string: X\nOpenGL renderer string: {renderer}\n"


@pytest.mark.parametrize("renderer", ["NVIDIA GeForce GTX 1660 Ti/PCIe/SSE2", "Mesa Intel(R) UHD Graphics 630"])
def test_a_gpu_renderer_is_accepted_and_named(renderer):
    assert virtualgl.gpu_renderer(glxinfo(renderer)) == renderer


@pytest.mark.parametrize(
    "output",
    [glxinfo("llvmpipe (LLVM 15.0.6, 256 bits)"), glxinfo("softpipe"), glxinfo("Software Rasterizer"), ""],
)
def test_software_or_unknown_rendering_is_an_error(output):
    with pytest.raises(RuntimeError, match="GPU"):
        virtualgl.gpu_renderer(output)
