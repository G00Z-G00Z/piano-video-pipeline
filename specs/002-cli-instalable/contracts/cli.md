# Contrato de la CLI

```text
piano-video setup [--gpu nvidia|intel] [--source RUTA_O_URL]
piano-video render   PIEZA [opciones]
piano-video preview  PIEZA --at SEGUNDOS [opciones]
piano-video thumbnail PIEZA [opciones]
piano-video validate PIEZA [--files] [opciones]
piano-video show     PIEZA [opciones]
piano-video --version
```

`setup` descarga `g00zg00z/piano-video:<versión>` (o `<versión>-gpu`) y la deja como `piano-video-pipeline:<versión>` (o `-gpu`); si la descarga falla, termina con 1. Con `--source` la construye desde esa carpeta o URL.

`PIEZA` es la carpeta de [una pieza](../../001-cli-de-video/contracts/carpeta-de-pieza.md).

## Capas de configuración

1. Valores de fábrica (`config/pipeline.toml`, dentro de la imagen).
2. `--config ARCHIVO`: la configuración de tu canal.
3. `PIEZA/piece.toml` (opcional).
4. Argumentos.

Las rutas escritas en un TOML son relativas a ese archivo. Las escritas como argumento (también en `--set`) son relativas a la carpeta actual.

## Opciones de `render`, `preview`, `thumbnail`, `validate` y `show`

| Opción | Clave TOML |
| --- | --- |
| `--title`, `--composer` | `piece.title`, `piece.composer` |
| `--midi ARCHIVO`, `--score ARCHIVO` | `piece.midi`, `piece.score` |
| `--narration ARCHIVO` | en lugar de `PIEZA/narration.toml` |
| `--pianist NOMBRE` | `channel.pianist` |
| `--audio synth\|ARCHIVO`, `--audio-offset S` | `audio.*` |
| `--background ARCHIVO` | `style.background` |
| `--speed N` | `style.visualizer.time-scale` (menor = más lento) |
| `--hands auto\|pitch\|smart\|off` | `style.hands.split` (`smart`: [spec 006](../../006-manos-smart/spec.md)) |
| `--left-color`, `--right-color` | `style.hands.left`, `right` |
| `--font NOMBRE` | `style.text.font` |
| `--width`, `--height`, `--fps` | `video.*` |
| `--set CLAVE=VALOR` (repetible) | cualquier clave; VALOR se lee como TOML y, si no lo es, como texto |

Si una clave llega por `--set` y por su opción, gana la opción.

Solo de `render`, `preview` y `thumbnail`:

| Opción | Qué hace |
| --- | --- |
| `--output CARPETA` | Dónde quedan `<pieza>.mp4`, `<pieza>.jpg` o `preview.png` (`./output/<pieza>`) |
| `--gpu nvidia\|intel` | Dibujar con GPU (antes: `setup --gpu`) |

Comunes: `--config`, `--json`, `--verbose`, `--mount CARPETA` (repetible; carpeta extra de solo lectura para rutas que un TOML nombre fuera de las conocidas).

El comando del equipo monta solo: la carpeta actual, la pieza, las carpetas de cada archivo nombrado en un argumento (lectura) y la de salida (escritura). No monta `/`, `/tmp` ni carpetas del sistema: taparían las de la imagen.

`render` escribe además la [miniatura](../../004-miniatura/contracts/miniatura.md) `<pieza>.jpg`; `thumbnail`, solo ella.

## Salida

- Sin `--json`: progreso y avisos; la última línea es `ok: <ruta>`.
- Con `--json`, stdout es un único objeto:

```json
{"ok": true, "command": "render", "output": "/ruta/mi-vals.mp4", "thumbnail": "/ruta/mi-vals.jpg", "duration": 66.75,
 "title": "...", "composer": "...", "pianist": "", "warnings": []}
```

```json
{"ok": false, "command": "render", "error": "falta el archivo ...", "warnings": []}
```

`thumbnail` (la ruta del JPG) solo está en `render` y `thumbnail`; en este último `output` es el mismo JPG y `duration` es `null`. En `validate` y `show`, `output` y `duration` son `null`; `show` agrega `"settings": {...}`.

## Códigos de salida

| Código | Significa |
| --- | --- |
| 0 | Bien |
| 1 | Falló la generación (herramienta, disco, alineación del audio) |
| 2 | Argumentos, configuración o archivos mal; Docker o la imagen faltan |
| 130 | Interrumpido |
