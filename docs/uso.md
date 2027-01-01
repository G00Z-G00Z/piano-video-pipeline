# Cómo usarlo

[← Documentación](README.md)

`piano-video` recibe la carpeta de una pieza (tu MIDI, tu audio y un `piece.toml`) y genera un video MP4 y su miniatura JPG: **una pieza por llamada**. No sube nada a ningún lado.

## Instalar

Necesitas [Docker](https://docs.docker.com/get-docker/) y [uv](https://docs.astral.sh/uv/getting-started/installation/), en Linux o macOS. No hace falta Python, ffmpeg, GPU ni pantalla.

```bash
uv tool install "git+https://github.com/G00Z-G00Z/piano-video-pipeline#subdirectory=launcher"
piano-video setup        # descarga la imagen de Docker; la primera vez tarda un poco
```

`piano-video` es un comando pequeño que corre esa imagen sobre tus carpetas. Para actualizar: `uv tool upgrade piano-video` y otra vez `piano-video setup`.

Para fijar una versión (comando e imagen quedan iguales), instala la etiqueta:

```bash
uv tool install "git+https://github.com/G00Z-G00Z/piano-video-pipeline@v0.5.0#subdirectory=launcher"
piano-video setup
```

Con la versión fija, `uv tool upgrade` no cambia de versión: para pasar a otra, repite `uv tool install --force` con la etiqueta nueva y `piano-video setup`.

`setup` descarga de Docker Hub la imagen de la misma versión que el comando. Para construirla tú (por ejemplo, si la descarga falla): `piano-video setup --source https://github.com/G00Z-G00Z/piano-video-pipeline.git#v0.5.0`, o `--source` con la carpeta de un clon.

## Ejemplos

Una pieza es una carpeta en cualquier lugar de tu equipo. Lo mínimo: `mi-vals/recording.mid`, `mi-vals/recording.mp3` (el audio de **esa misma toma**) y `mi-vals/piece.toml`:

```toml
[piece]
title = "Título"
composer = "Compositor"
midi = "recording.mid"

[audio]
source = "file"            # o "synth", y borra la línea de abajo
file = "recording.mp3"
```

```bash
piano-video validate mi-vals --files     # revisa configuración y archivos
piano-video preview mi-vals --at 20      # un cuadro: output/mi-vals/preview.png
piano-video render mi-vals               # output/mi-vals/mi-vals.mp4 y mi-vals.jpg
piano-video thumbnail mi-vals            # solo la miniatura
piano-video show mi-vals                 # la configuración final, en JSON
```

La salida queda en `./output/<pieza>/` (o en `--output CARPETA`); el nombre de la carpeta de la pieza es el nombre del video.

Sin `piece.toml`, todo por argumentos y con sonido sintetizado:

```bash
mkdir mi-vals
piano-video render mi-vals --title "Vals" --composer "Chopin" --midi ~/grabaciones/vals.mid
```

Con la configuración de tu canal y cambios sueltos:

```bash
piano-video render mi-vals --config canal.toml --pianist "Tu nombre" --background fondo.jpg --speed 0.4
piano-video render mi-vals --hands pitch --set style.visualizer.show-particles=false
piano-video render mi-vals --audio otra-toma.wav --audio-offset -1.95
```

`render` calcula en qué punto del audio empieza el MIDI e imprime `alineación de audio: desfase …, confianza …`. Revisa los `AVISO`: si el audio y el MIDI no son la misma toma, se detiene con un error.

Opcional en la carpeta:

- **Partitura:** un MusicXML, con `score = "score.musicxml"` en `[piece]`; decide qué mano toca cada nota.
- **Narración:** tarjetas de texto en `narration.toml` ([formato](configuracion.md#narración)).

Para varios videos, llama el comando varias veces.

## Miniatura

`render` deja junto al video `<pieza>.jpg` (1280×720, menos de 2 MB): el título, el compositor y el pianista sobre el momento de la pieza con más notas en pantalla. Para generar solo esa imagen:

```bash
piano-video thumbnail mi-vals            # output/mi-vals/mi-vals.jpg
```

Acepta los mismos argumentos que `render` (`--title`, `--pianist`, `--font`, `--left-color`, `--background`, `--output`…) y con los mismos da la misma imagen. Solo necesita el MIDI, no el audio.

## Usar la imagen de Docker directamente

Sin `uv`, la imagen de Docker Hub es la misma CLI: ver [usarla con `docker run`](docker.md#usarla-con-docker-run), también con GPU. Cómo se publica: [publicar una versión](docker.md#publicar-una-versión).

## Configurar

De menor a mayor prioridad: valores de fábrica, `--config tu-canal.toml`, `piece.toml` y argumentos. Todas las claves y sus argumentos están en [Configuración](configuracion.md). Un `canal.toml` típico:

```toml
[channel]
pianist = "Tu nombre"       # portada y crédito; de fábrica no hay

[style]
background = "fondo.jpg"    # imagen 16:9, junto a este archivo
```

## Carpetas que ve el comando

El video se genera dentro de Docker, que solo ve: la carpeta actual, la pieza, las carpetas de los archivos que nombres en un argumento (todas de solo lectura) y la de salida. Si un TOML nombra un archivo en otro lado, agrégalo con `--mount CARPETA`. No se puede usar `/`, `/tmp` ni carpetas del sistema como carpeta actual o de salida (sus subcarpetas en `/tmp` sí).

## Dibujar con GPU (opcional)

Por defecto MIDIVisualizer dibuja por software. En Linux puede usar una GPU NVIDIA o Intel a través de [VirtualGL](https://virtualgl.org/); el video se codifica con x264 en la CPU, salvo que pidas [NVENC](#x264-contra-nvenc) (aún sin publicar).

```bash
piano-video setup --gpu nvidia          # o intel; crea una segunda imagen
piano-video render mi-vals --gpu nvidia
```

- **NVIDIA:** requiere el [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) y un driver con `libnvidia-gpucomp.so` en `/usr/lib/x86_64-linux-gnu/` (Ubuntu y derivados).
- **Intel:** no requiere nada extra; la tarjeta y los grupos `video` y `render` se detectan solos.

Si OpenGL terminara dibujando por software, el comando falla en vez de seguir lento.

## Desde otro programa

Con `--json`, stdout es un solo objeto y todo lo demás va a stderr:

```json
{"ok": true, "command": "render", "output": "/ruta/mi-vals.mp4", "thumbnail": "/ruta/mi-vals.jpg", "duration": 66.75,
 "title": "Vals", "composer": "Chopin", "pianist": "", "warnings": []}
```

| Código | Significa |
| --- | --- |
| 0 | Bien |
| 1 | Falló la generación (herramienta, disco, alineación del audio) |
| 2 | Argumentos, configuración o archivos mal; falta Docker o la imagen |
| 130 | Interrumpido |

Un error no muestra el traceback; `--verbose` sí. El [contrato](../specs/002-cli-instalable/contracts/cli.md) tiene el detalle.

## Desde el clon (desarrollo)

Sin instalar nada más que Docker con Compose:

```bash
git clone https://github.com/G00Z-G00Z/piano-video-pipeline
cd piano-video-pipeline
cp .env.example .env
printf 'HOST_UID=%s\nHOST_GID=%s\n' "$(id -u)" "$(id -g)" >> .env   # para que los videos sean tuyos
docker compose build
docker compose run --rm pipeline validate pieces/arabesque
docker compose run --rm pipeline render pieces/arabesque --audio synth
```

El render del Arabesque necesita un MIDI en `pieces/arabesque/recording.mid` (las grabaciones no van en git). Para generar uno de demostración desde la partitura (suena mecánico):

```bash
docker compose run --rm -T --entrypoint python pipeline -c "
import sys, tempfile, partitura
from partitura.score import unfold_part_maximal
part = unfold_part_maximal(partitura.load_musicxml('pieces/arabesque/score.musicxml').parts[0])
with tempfile.NamedTemporaryFile(suffix='.mid') as out:
    partitura.save_score_midi(part, out.name)
    sys.stdout.buffer.write(open(out.name, 'rb').read())
" > pieces/arabesque/recording.mid
```

- Con canciones fuera del repo: `PIECES_DIR` y `OUTPUT_DIR` en `.env` (las dos carpetas tienen que existir). En los comandos se sigue escribiendo `pieces/<pieza>`.
- `--output` tiene que ser una carpeta montada, por ejemplo dentro de `output/`.
- GPU: en `.env`, no con `--gpu`:

  ```bash
  COMPOSE_FILE=compose.yaml:compose.gpu-nvidia.yaml
  NVIDIA_DRIVER_VERSION=555.58.02   # nvidia-smi --query-gpu=driver_version --format=csv,noheader
  # o Intel:
  COMPOSE_FILE=compose.yaml:compose.gpu-intel.yaml
  INTEL_CARD=/dev/dri/card1         # ls -l /dev/dri/by-path
  VIDEO_GID=44                      # getent group video
  RENDER_GID=110                    # getent group render
  ```

  Luego `docker compose build` y los mismos comandos.

## Recursos que consume

Medido a mano en un Intel i7-9750H (6 núcleos, 12 hilos) con 16 GB de RAM. Arabesque, 66.75 s a 1080p60 con grabación, una corrida por columna:

| Medida | Software (sin GPU) | NVIDIA GTX 1660 Ti Max-Q | Intel UHD 630 |
| --- | --- | --- | --- |
| Tiempo total del `render` | 5 min 49 s | 2 min 33 s | 2 min 44 s |
| Dibujar | 4 min 49 s | 1 min 33 s | 1 min 43 s |
| Codificar (x264, CPU) | 54 s | 54 s | 55 s |
| CPU, promedio (pico) de 12 hilos | 9.6 (10.7) | 7.1 (8.6) | 6.9 (8.7) |
| Memoria, pico (en uso activo) | 1.8 GB (1.2 GB) | 1.7 GB (1.1 GB) | 1.7 GB (1.1 GB) |
| Disco temporal | 586 MB | 0.43 GB | 0.44 GB |
| Video final | 24 MB | 24 MB | 24 MB |
| Imagen de Docker | 1.61 GB | 1.63 GB | 1.63 GB |

El dibujo con GPU es unas 3 veces más rápido y los cuadros se ven igual (las partículas no son idénticas píxel a píxel). El `preview` por software tarda 20 s; con GPU no se midió. La tabla se midió con cuadros PNG (`render.frames = "png"`, el único camino hasta la versión 0.4.0).

El tiempo de construcción de la imagen no se midió.

### Cuadros por tubería contra PNG

Ballade de Burgmüller (106.88 s, 860 notas, 1080p60 con grabación y un fondo con mucho detalle), mismo equipo con la GTX 1660 Ti, una corrida por columna. Los dos MP4 y las dos miniaturas salieron idénticos byte por byte.

| Medida | `png` | `pipe` (de fábrica) |
| --- | --- | --- |
| Tiempo total del `render` | 17 min 2 s | 1 min 45 s |
| Alinear audio y manos | 11 s | 11 s |
| Dibujar y codificar el video | 14 min 47 s + 1 min 37 s | 1 min 33 s (a la vez) |
| Miniatura | 27 s | 2 s |
| Disco temporal | 6.44 GB | 40 MB |
| GPU, uso promedio | 13 % | 33 % |

Con PNG casi todo el tiempo se iba en comprimir los cuadros (LodePNG, dentro de MIDIVisualizer), y por eso un fondo con grano o mucho detalle tardaba mucho más: 0.97 MB por cuadro y 8 cuadros por segundo, contra 0.08 MB y 47 con el fondo de fábrica. Con la tubería MIDIVisualizer dibuja unos 170 cuadros por segundo y el límite es x264.

`render.preset` cambia la velocidad de x264. En 10 s de la Ballade: `medium` 77 cuadros por segundo, 4.5 MB, SSIM 0.9906; `fast` 91, 4.5 MB, 0.9904; `veryfast` 99, 4.1 MB, 0.9889.

### x264 contra NVENC

> NVENC (`render.encoder = "nvenc"`) está en `main` y **todavía no se publica**: la imagen 0.5.0 no lo tiene. Para usarlo antes, construye la imagen desde un clon de `main`, con `piano-video setup --gpu nvidia --source .` (reemplaza tu imagen `-gpu` local; repite `piano-video setup --gpu nvidia` para volver a la publicada) o con [Docker Compose](#desde-el-clon-desarrollo). Luego:
>
> ```bash
> piano-video render mi-vals --gpu nvidia --set render.encoder=nvenc
> ```
>
> Si NVENC no está disponible, `render` se detiene antes de dibujar.

Con la tubería, lo que limita es la CPU en ffmpeg: solo poner el texto y convertir a YUV da unos 118 cuadros por segundo, x264 `medium` solo unos 94 y juntos 63-68. NVENC saca la codificación de la CPU. Ballade completa con `--gpu nvidia`, SSIM y PSNR contra la misma salida codificada sin pérdida:

| Medida | `x264` (de fábrica) | `nvenc`, `cq 23` | `nvenc`, `cq 32` |
| --- | --- | --- | --- |
| Tiempo total del `render` | 1 min 54 s | 1 min 21 s | 1 min 19 s |
| Dibujar y codificar | 1 min 42 s (63 cuadros/s) | 1 min 8 s (94) | 1 min 7 s (96) |
| CPU de ffmpeg (100 % = un hilo) | 744 % | 346 % | 341 % |
| Uso de GPU / del codificador | 34 % / 0 % | 43 % / 42 % | 43 % / 42 % |
| Video final | 54 MB | 101 MB | 51 MB |
| SSIM | 0.9963 | 0.9960 | 0.9908 |
| PSNR promedio (mínimo) | 50.0 dB (46.9) | 51.8 dB (49.7) | 44.5 dB (41.7) |

Con `cq 23` la calidad es equivalente a la de x264. Con el mismo peso (`cq 32`) NVENC pierde detalle fino en la lluvia y el fondo.
