# Cómo correrlo

[← Arquitectura](README.md)

## Requisitos

- Con Docker: nada más. La imagen ([`Dockerfile`](../../Dockerfile)) trae Python 3.12, ffmpeg, FluidSynth, el soundfont `FluidR3_GM.sf2`, cairo y las fuentes.
- Sin Docker: Python 3.12 o más y [uv](https://docs.astral.sh/uv/). Para renderizar hacen falta además `ffmpeg`, `fluidsynth` y un soundfont (audio sintetizado), la librería cairo (modo `score`) y las fuentes DejaVu y EB Garamond (si faltan, se usa otra fuente sin avisar).

Los comandos se corren desde la raíz del repo, porque las rutas por defecto son relativas a la carpeta actual.

```bash
docker compose run --rm pipeline validate pieces/arabesque
uv run piano-video validate pieces/arabesque
uv run pytest
```

Un clon nuevo no puede renderizar el Arabesque: `piece.toml` pide `recording.mid` y `recording.mp3`, que no están en git.

## Opciones reales

La fuente es [`cli.py`](../../src/piano_video/cli.py).

```text
piano-video [--config ARCHIVO] <comando> PIEZA [opciones]
```

`PIEZA` es la carpeta de la pieza. `--config` va **antes** del comando. Su valor por defecto es `config/pipeline.toml`. Los temas se buscan en `<carpeta de --config>/../themes`.

| Comando | Opciones | Por defecto | Qué hace |
| --- | --- | --- | --- |
| `validate` | `--files` | apagado | Revisa la configuración y la narración. Con `--files` exige que existan los archivos |
| `show` | ninguna | | Imprime en JSON la configuración combinada |
| `render` | `--output CARPETA` | `output/<nombre de la pieza>` | Genera `<pieza>.mp4` |
| | `--mode score\|tiles` | `video.mode` | Cambia el modo en esta corrida |
| | `--audio synth\|ARCHIVO` | sección `audio` | `synth` sintetiza el MIDI; otra cosa es la ruta de un audio |
| | `--audio-offset SEGUNDOS` | `audio.offset` o estimado | Segundo del audio donde cae el segundo 0 del MIDI. Solo con audio de archivo |
| `preview` | `--at SEGUNDOS` (obligatorio) | | Guarda un cuadro en `preview.png`. Es el segundo del video, no de la pieza |
| | `--output CARPETA`, `--mode` | igual que `render` | |

`preview` no tiene `--audio` ni `--audio-offset`. Aun así prepara el audio completo (sintetiza o alinea), porque de él sale la duración del video.

El comando termina con código 0 si todo va bien y 1 si hay un error de configuración o de render. Una opción mal escrita termina con código 2 (argparse).

## Valores fijos en el código

Estos valores no se configuran desde TOML:

| Valor | Dónde |
| --- | --- |
| Portada de 3.5 s en `tiles`, 3.5 s de entrada en `score`, 2 s de cola | `render.py:17-19` |
| H.264 `libx264`, preset `medium`, CRF 20, AAC 192 kb/s, 48 kHz | `video.py:56-61` |
| Pico de audio en −1 dBTP | `video.py:29` |
| Ganancia de FluidSynth 0.6 | `audio.py:44` |
| Teclado de 88 teclas, 17 % del alto | `tiles.py:23`, `tiles.py:65` |
| División de manos en el do central (nota 60) | `tiles.py:40` |
