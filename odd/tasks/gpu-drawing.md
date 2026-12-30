# Feature: gpu-drawing

Objective: optional GPU drawing for MIDIVisualizer (VirtualGL, NVIDIA and Intel), off by default.

Why: drawing is most of the render time.

## Scope and constraints

- Default `docker compose` path and image unchanged; CI needs no GPU.
- Opt in per GPU with a compose override; encoding stays x264.
- Fail when a GPU is requested and OpenGL renders by software.
- Nothing installed on the host.

## Tasks

- [x] G1 Pure logic (test first), adapter, `gpu` build target, compose overrides (route: delegated writer).
- [x] G2 Measure full Arabesque renders on both GPUs and document them.

## Verification

- `tests/test_virtualgl.py` failed before the module existed; then `docker compose run --rm --build test`: 136 passed.
- `docker compose build` and `validate pieces/arabesque`: ok.
- Both overrides: `config`, build and full render (NVIDIA 2 min 33 s, Intel 2 min 44 s; software 5 min 49 s).
- GPU requested without a GPU: clear error, both in the `gpu` and the default image.

## Progress

- Engram mirror: pending (Engram tools unavailable).
- Next: the owner compares the videos in `output/measure-gpu-*`.
