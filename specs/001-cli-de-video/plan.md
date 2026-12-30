# Plan: generar videos desde la línea de comandos

**Spec**: [spec.md](spec.md) | **Fecha**: 2026-12-30

## Contexto técnico

- **Lenguaje**: Python 3.12 o posterior, con `uv`.
- **Dependencias**: mido, numpy, partitura, parangonar; MIDIVisualizer 7.3, ffmpeg con libass, FluidSynth.
- **Almacenamiento**: archivos; no hay base de datos.
- **Pruebas**: pytest, más un render mínimo real en CI.
- **Plataforma**: contenedor Linux; GPU NVIDIA o Intel opcional.

## Revisión de la constitución

Cumple II a VI. El principio I queda completo con las [tareas pendientes](tasks.md).

## Estructura

Ya existe; está descrita en [Arquitectura](../../docs/arquitectura/README.md):

```text
src/piano_video/
  domain/       # reglas, sin archivos ni programas
  application/  # casos de uso y puertos
  adapters/     # TOML, MIDI, partitura, ffmpeg, FluidSynth, MIDIVisualizer, ASS
  cli.py
config/  assets/  pieces/  tests/
```

## Base de partida

La versión vigente es la rama `claude/project-thread-0fcjwd`, todavía sin pasar a `main`. Todo el trabajo de estos specs parte de ella.
