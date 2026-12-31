"""The command on the user's computer: what it mounts and runs, without Docker."""

import json
import os
import tomllib
from pathlib import Path

import pytest

from piano_video import arguments
from piano_video_launcher import __version__, cli, command, host
from piano_video_launcher.errors import LauncherError

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def tree(tmp_path):
    """work/ is the current folder; the piece and its files are elsewhere."""
    for folder in ("work", "songs/mi vals", "files"):
        (tmp_path / folder).mkdir(parents=True)
    for name in ("files/a.mp3", "files/canal.toml", "files/bg.png"):
        (tmp_path / name).write_bytes(b"")
    return tmp_path


def plan(tree, *args, name="render"):
    return command.plan(name, args, tree / "work")


def test_it_mounts_only_what_the_command_names(tree):
    result = plan(tree, "../songs/mi vals", "--audio", "../files/a.mp3", "--config=../files/canal.toml")
    assert result.mounts == {
        str(tree / "work"): False,
        str(tree / "songs/mi vals"): False,
        str(tree / "files"): False,
        str(tree / "work/output/mi vals"): True,
    }
    assert result.args == [
        "render", str(tree / "songs/mi vals"), "--audio", str(tree / "files/a.mp3"),
        "--config", str(tree / "files/canal.toml"),
    ]


def test_output_mount_and_set_paths(tree):
    result = plan(
        tree, str(tree / "songs/mi vals"), "--output", ".", "--mount", "../songs",
        "--set", "style.background=../files/bg.png", "--set", "video.fps=15", "--audio", "synth",
        "--audio-offset", "-1.5",
    )
    assert result.output == tree / "work" and result.mounts[str(tree / "work")] is True
    assert result.mounts[str(tree / "songs")] is False and result.mounts[str(tree / "files")] is False
    assert f"style.background={tree / 'files/bg.png'}" in result.args
    assert result.args[-4:] == ["--audio", "synth", "--audio-offset", "-1.5"]


def test_reading_commands_mount_no_output(tree):
    assert not any(plan(tree, "../songs/mi vals", name="validate").mounts.values())


def test_linked_files_and_folders_mount_their_real_place(tree):
    (tree / "work/vals").symlink_to(tree / "songs/mi vals")
    (tree / "songs/mi vals/recording.mp3").symlink_to(tree / "files/a.mp3")
    result = plan(tree, "vals")
    assert {str(tree / "work/vals"), str(tree / "songs/mi vals"), str(tree / "files")} <= set(result.mounts)
    assert result.output == tree / "work/output/vals"


@pytest.mark.parametrize(
    "args, message",
    [
        (["nada"], "no existe la carpeta de la pieza"),
        (["../songs/mi vals", "--midi", "x.mid"], "--midi: no existe"),
        (["../songs/mi vals", "--mount", "x"], "--mount"),
        (["../songs/mi vals", "--set", "piece.midi=x.mid"], "no existe"),
        (["../songs/mi vals", "--output", "/tmp"], "taparía"),
    ],
)
def test_wrong_paths_are_explained_before_docker(tree, args, message):
    with pytest.raises(LauncherError, match=message):
        plan(tree, *args)


def test_it_does_not_run_from_a_folder_that_would_hide_the_image():
    with pytest.raises(LauncherError, match="entra a una carpeta"):
        command.plan("render", ["x"], Path("/"))


@pytest.mark.parametrize("args", [["vals", "--help"], ["--nope", "x"], ["vals", "--title"]])
def test_lines_the_image_will_reject_mount_nothing(tree, args):
    result = plan(tree, *args)
    assert result.mounts == {} and result.args == ["render", *args]


def test_the_docker_command(tree):
    invocation = plan(tree, "../songs/mi vals", "--json")
    run = command.docker_run(invocation, tree / "work", "1000:1001")
    assert run[:7] == ["docker", "run", "--rm", "--pull", "never", "--user", "1000:1001"]
    image = run.index(f"piano-video-pipeline:{__version__}")
    assert run[image + 1 :] == ["render", str(tree / "songs/mi vals"), "--json"]
    assert f"type=bind,source={tree / 'work'},target={tree / 'work'},readonly" in run
    assert run[run.index("--workdir") + 1] == str(tree / "work")


def test_a_path_with_a_comma_is_quoted():
    assert command.bind("/a,b", True) == ["--mount", 'type=bind,"source=/a,b","target=/a,b"']


def test_gpu_arguments_mirror_the_compose_files(tree):
    nvidia = command.nvidia_args("555.58", host.NVIDIA_LIBRARY)
    intel = command.intel_args("/dev/dri/card1", 44, 110)
    library = f"{host.NVIDIA_LIBRARY}.555.58"
    assert nvidia == [
        "--gpus", "all", "--env", "PIANO_VIDEO_VGL_DEVICE=egl", "--env", "NVIDIA_DRIVER_CAPABILITIES=all",
        "--mount", f"type=bind,source={library},target={library},readonly",
    ]
    assert intel == [
        "--device", "/dev/dri:/dev/dri", "--group-add", "44", "--group-add", "110",
        "--env", "PIANO_VIDEO_VGL_DEVICE=/dev/dri/card1",
    ]
    compose = (ROOT / "compose.gpu-nvidia.yaml").read_text() + (ROOT / "compose.gpu-intel.yaml").read_text()
    for part in ("PIANO_VIDEO_VGL_DEVICE: egl", "NVIDIA_DRIVER_CAPABILITIES: all", str(host.NVIDIA_LIBRARY),
                 "/dev/dri:/dev/dri", "VIDEO_GID", "RENDER_GID"):
        assert part in compose
    invocation = plan(tree, "../songs/mi vals", "--gpu", "intel")
    run = command.docker_run(invocation, tree / "work", None, intel)
    assert f"piano-video-pipeline-gpu:{__version__}" in run and run[-2:] == ["--gpu", "intel"]


def test_the_launcher_knows_every_option_of_the_image():
    commands = arguments.build_parser()._subparsers._group_actions[0].choices
    assert set(commands) == set(command.COMMANDS)
    for parser in commands.values():
        for action in parser._actions:
            for option in action.option_strings:
                assert option in (command.FLAGS if action.nargs == 0 else command.VALUE_OPTIONS), option


def test_launcher_and_image_share_the_version():
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"] == __version__
    # the launcher takes its package version from __version__, never from a second copy
    launcher = tomllib.loads((ROOT / "launcher/pyproject.toml").read_text())
    assert launcher["project"]["dynamic"] == ["version"]
    assert launcher["tool"]["hatch"]["version"]["path"] == "src/piano_video_launcher/__init__.py"
    locked = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
    assert [p["version"] for p in locked if p["name"] == "piano-video-pipeline"] == [__version__]


def test_a_missing_image_says_to_run_setup(tree, capsys, monkeypatch):
    monkeypatch.chdir(tree / "work")
    monkeypatch.setattr(host, "check_docker", lambda: None)
    monkeypatch.setattr(host, "has_image", lambda name: False)
    assert cli.main(["render", "../songs/mi vals", "--json"]) == 2
    captured = capsys.readouterr()
    assert "piano-video setup" in captured.err and json.loads(captured.out)["ok"] is False
    assert not (tree / "work/output").exists()


def test_a_missing_docker_is_explained(capsys, monkeypatch):
    monkeypatch.setattr(host.shutil, "which", lambda name: None)
    assert cli.main(["setup"]) == 2
    assert "falta Docker" in capsys.readouterr().err


@pytest.mark.parametrize(
    "args, message",
    [(["borrar"], "comando desconocido"), (["setup", "--source", "nada"], "no existe"),
     (["setup", "--gpu", "amd"], "argumentos de setup")],
)
def test_wrong_launcher_arguments_exit_2(capsys, args, message):
    assert cli.main(args) == 2
    assert message in capsys.readouterr().err


@pytest.mark.parametrize(
    "code, stdout, expected, message",
    [(0, '{"ok": true}\n', 0, ""), (2, '{"ok": false}\n', 2, ""), (137, "", 1, "memoria"),
     (125, "", 2, "no pudo arrancar"), (1, "", 1, "sin respuesta")],
)
def test_exit_codes_of_the_container(tree, capsys, monkeypatch, code, stdout, expected, message):
    monkeypatch.chdir(tree / "work")
    monkeypatch.setattr(host, "check_docker", lambda: None)
    monkeypatch.setattr(host, "has_image", lambda name: True)
    monkeypatch.setattr(cli, "_wait", lambda docker_command, capture: (code, stdout, False))
    assert cli.main(["validate", "../songs/mi vals", "--json"]) == expected
    captured = capsys.readouterr()
    assert message in captured.err and json.loads(captured.out)["ok"] is (expected == 0)


def test_help_and_version(capsys):
    assert cli.main(["--help"]) == 0 and "setup" in capsys.readouterr().out
    assert cli.main(["--version"]) == 0 and __version__ in capsys.readouterr().out
    assert cli.main([]) == 2


@pytest.mark.skipif(os.name != "posix", reason="POSIX only")
def test_setup_builds_the_target_of_the_gpu(tmp_path, monkeypatch, capsys):
    # the test image has no Dockerfile of its own
    (tmp_path / "Dockerfile").touch()
    calls = []

    class Done:
        returncode = 0

    monkeypatch.setattr(host, "check_docker", lambda: None)
    monkeypatch.setattr(host, "image_version", lambda name: __version__)
    monkeypatch.setattr(cli.subprocess, "run", lambda args, **kwargs: calls.append(args) or Done())
    assert cli.main(["setup", "--source", str(tmp_path), "--gpu", "nvidia"]) == 0
    assert calls == [["docker", "build", "--target", "gpu", "--tag",
                      f"piano-video-pipeline-gpu:{__version__}", str(tmp_path)]]


@pytest.mark.parametrize("gpu, suffix", [([], ""), (["--gpu", "intel"], "-gpu")])
def test_setup_pulls_the_published_image_and_tags_it(monkeypatch, gpu, suffix):
    calls = []

    class Done:
        returncode = 0

    monkeypatch.setattr(host, "check_docker", lambda: None)
    monkeypatch.setattr(host, "image_version", lambda name: __version__)
    monkeypatch.setattr(cli.subprocess, "run", lambda args, **kwargs: calls.append(args) or Done())
    assert cli.main(["setup", *gpu]) == 0
    published = f"g00zg00z/piano-video:{__version__}{suffix}"
    assert calls == [["docker", "pull", published],
                     ["docker", "tag", published, f"piano-video-pipeline{suffix}:{__version__}"]]


def test_a_failed_pull_suggests_building_from_source(monkeypatch, capsys):
    class Failed:
        returncode = 1

    monkeypatch.setattr(host, "check_docker", lambda: None)
    monkeypatch.setattr(cli.subprocess, "run", lambda args, **kwargs: Failed())
    assert cli.main(["setup"]) == 1
    assert f"setup --source {cli.REPOSITORY}" in capsys.readouterr().err
