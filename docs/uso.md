# Cómo usarlo

[← Documentación](README.md)

Este repo es un programa de línea de comandos (`piano-video`) que corre dentro de una imagen de Docker. Recibe una carpeta por pieza (tu MIDI, tu audio y un `piece.toml`) y entrega un video MP4.

## Requisitos

Solo [Docker](https://docs.docker.com/get-docker/) con Compose. No se instala nada más: no hace falta Python, ffmpeg, GPU ni pantalla.

## Del clon al video

```bash
git clone https://github.com/G00Z-G00Z/piano-video-pipeline
cd piano-video-pipeline
cp .env.example .env
printf 'HOST_UID=%s\nHOST_GID=%s\n' "$(id -u)" "$(id -g)" >> .env   # para que los videos sean tuyos
docker compose build                                                 # la primera vez tarda varios minutos
docker compose run --rm pipeline validate pieces/arabesque
```

Para generar el video falta la grabación (las grabaciones no van en git). Pon tus archivos en `pieces/arabesque/` como `recording.mid` y `recording.mp3`, o usa solo tu MIDI con sonido sintetizado:

```bash
cp mi-arabesque.mid pieces/arabesque/recording.mid
docker compose run --rm pipeline render pieces/arabesque --audio synth
```

El video queda en `output/arabesque/arabesque.mp4`.

### Sin ningún MIDI

Para probar, genera uno de demostración desde la partitura incluida (suena mecánico):

```bash
docker compose run --rm -T --entrypoint python pipeline -c "
import sys, tempfile, partitura
from partitura.score import unfold_part_maximal
part = unfold_part_maximal(partitura.load_musicxml('pieces/arabesque/score.musicxml').parts[0])
with tempfile.NamedTemporaryFile(suffix='.mid') as out:
    partitura.save_score_midi(part, out.name)
    sys.stdout.buffer.write(open(out.name, 'rb').read())
" > pieces/arabesque/recording.mid
docker compose run --rm pipeline render pieces/arabesque --audio synth
```

## Agregar tu canción

1. Crea una carpeta para la pieza, por ejemplo `pieces/mi-vals/`, y pon ahí `recording.mid` (el MIDI de tu interpretación) y `recording.mp3` (el audio de **esa misma toma**).
2. Crea `pieces/mi-vals/piece.toml`. Esto es todo lo necesario:

   ```toml
   [piece]
   title = "Título"
   composer = "Compositor"
   midi = "recording.mid"

   [audio]
   source = "file"            # o "synth", y borra la línea de abajo
   file = "recording.mp3"
   ```

3. Revisa, mira un cuadro y genera el video:

   ```bash
   docker compose run --rm pipeline validate pieces/mi-vals --files
   docker compose run --rm pipeline preview pieces/mi-vals --at 20    # output/mi-vals/preview.png
   docker compose run --rm pipeline render pieces/mi-vals             # output/mi-vals/mi-vals.mp4
   ```

El nombre de la carpeta es el nombre de la salida.

`render` calcula solo en qué punto del audio empieza el MIDI e imprime `alineación de audio: desfase …, confianza …` con el detalle por tramos. Revisa los `AVISO`: si el audio y el MIDI no son la misma toma, se detiene con un error.

Opcional:

- **Partitura:** pon el MusicXML en la carpeta y agrega `score = "score.musicxml"` en `[piece]`; decide qué mano toca cada nota.
- **Narración:** tarjetas de texto en `narration.toml` ([formato](configuracion.md#narración)).

## Canciones en otra carpeta

Tus canciones pueden vivir fuera del repo (otro repo, una carpeta de Drive). Edita `.env`:

```bash
PIECES_DIR=/ruta/a/mis/canciones
OUTPUT_DIR=/ruta/a/mis/videos     # opcional
```

- Cada pieza es una subcarpeta de `PIECES_DIR`. En los comandos se sigue escribiendo `pieces/<pieza>`: es el nombre de esa carpeta dentro del contenedor.
- Con `OUTPUT_DIR`, lo que los mensajes llaman `output/<pieza>/` queda en `OUTPUT_DIR/<pieza>/`.
- Las dos carpetas tienen que existir. Las rutas relativas se cuentan desde la carpeta del repo.
- Las rutas dentro de `piece.toml` son relativas a la carpeta de la pieza, así que todo lo que use (fondo, audio, partitura) va dentro de `PIECES_DIR`.
- Mientras `PIECES_DIR` apunte a otro lado, el Arabesque del repo no se ve. Para usarlo una vez: `PIECES_DIR=./pieces docker compose run --rm pipeline ...`.
- **Drive:** la sincronización todavía es manual. Baja la carpeta a tu equipo (o usa el cliente de sincronización que ya tengas) y apunta `PIECES_DIR` a ella.

## Opciones que más se cambian

Van en el `piece.toml` de la pieza (solo esa) o en [`config/pipeline.toml`](../config/pipeline.toml) (todos los videos). Si tus canciones están fuera del repo, ponlas en `piece.toml` para no tocar el repo.

```toml
[channel]
pianist = "Tu nombre"       # portada y crédito; "" lo quita

[style]
background = "fondo.jpg"    # imagen 16:9, junto al piece.toml

[style.hands]
split = "pitch"             # "auto": por partitura; "pitch": sin partitura, por altura; "off": un color
left = "#2cf2dc"
right = "#ffbf2e"

[style.visualizer]
time-scale = 0.4            # menor = notas caen más lento (normal 0.5)
keyboard-size = 0.25        # alto del teclado (normal 0.2)
show-particles = false
```

- El nombre del canal es `Eduardo Gómez`: cámbialo por el tuyo.
- Sin partitura, `auto` usa un solo color (`right`). `pitch` pone a la izquierda lo que está debajo del do central, y falla si una mano cruza esa nota ([detalle](configuracion.md#separación-de-manos)).
- Si la alineación automática falla: `audio.offset` en `[audio]`, o `--audio-offset SEGUNDOS`.

`docker compose run --rm pipeline show pieces/<pieza>` imprime la configuración final. Todas las opciones están en [Configuración](configuracion.md).

## Subir a YouTube

Con el video ya revisado: `docker compose run --rm youtube upload pieces/<pieza>`. La configuración de Google se hace una sola vez y está en [Subir a YouTube](youtube.md).

## Recursos que consume

Medido a mano en un Intel i7-9750H (6 núcleos, 12 hilos) con 16 GB de RAM, sin GPU (dibujo por software). Arabesque, 66.75 s a 1080p60 con grabación:

| Medida | Valor |
| --- | --- |
| Tiempo total del `render` | 5 min 49 s (dibujar 4 min 49 s, codificar 54 s) |
| CPU | 9.6 de 12 hilos en promedio, pico de 10.7 |
| Memoria | pico de 1.8 GB (1.2 GB en uso activo) |
| Disco temporal | 586 MB |
| Video final | 24 MB |
| Imagen de Docker | 1.61 GB |
| `preview` | 20 s |

El tiempo de construcción de la imagen no se midió.

Segunda pieza medida en el mismo equipo (Ballade de Burgmüller, 106.88 s, 860 notas, 1080p60 con grabación): el `render` tardó 8 min 50 s, usó 0.90 GB de disco temporal y el video pesa 38 MB.
