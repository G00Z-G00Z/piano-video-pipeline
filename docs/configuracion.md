# Configuración

[← Documentación](README.md)

Todo se escribe en TOML:

1. [`config/pipeline.toml`](../config/pipeline.toml): valores por defecto del canal, incluido el estilo de todos los videos.
2. `pieces/<pieza>/piece.toml`: datos de la pieza. Puede sobrescribir cualquier valor.
3. La línea de comandos: solo el audio (`--audio`, `--audio-offset`).

Las tablas se combinan clave por clave; gana la capa de abajo. Una sección o clave desconocida es un error (menos dentro de `[style.visualizer]`, ver [abajo](#opciones-de-midivisualizer)). `show` imprime el resultado.

## Canal, video y audio

| Clave | Qué controla | Valores |
| --- | --- | --- |
| `channel.pianist` | Quién toca: portada y crédito de la esquina | texto de una línea, hasta 60 caracteres; `""` lo quita |
| `video.width`, `video.height` | Tamaño del video | enteros positivos pares |
| `video.fps` | Cuadros por segundo | entero positivo |
| `audio.source` | De dónde sale el sonido | `synth` (FluidSynth desde el MIDI) o `file` (audio grabado) |
| `audio.soundfont` | Sonido de piano para `synth` (ruta dentro del contenedor) | ruta a un `.sf2` |
| `audio.file` | Audio para `file`, relativo a la carpeta de la pieza | mp3, wav o lo que lea ffmpeg |
| `audio.offset` | Opcional: segundo del audio donde cae el segundo 0 del MIDI; si está, no se estima | número (puede ser negativo) |
| `audio.scale` | Opcional, solo junto a `offset`: segundos de audio por segundo de MIDI | número positivo |
| `text.language` | Idioma del título y la descripción en YouTube | código como `es` |
| `text.subtitles` | Reservada: todavía no hace nada | |
| `publish.*` | Lo que se manda a YouTube ([Subir a YouTube](youtube.md#configurar-título-descripción-y-miniatura)) | |

## Datos de la pieza

```toml
[piece]
title = "Arabesque"
composer = "Friedrich Burgmüller"
midi = "recording.mid"      # relativo a la carpeta de la pieza
score = "score.musicxml"    # opcional; si se nombra, el archivo tiene que existir

[audio]
source = "file"
file = "recording.mp3"      # no va en git
```

La partitura solo decide qué mano toca cada nota; si se usa o no lo dice [`style.hands.split`](#separación-de-manos).

## Estilo

```toml
[style]
background = "fondo.jpg"   # imagen, relativa al archivo que la nombra

[style.hands]
left = "#2cf2dc"
right = "#ffbf2e"
split = "auto"             # "auto", "pitch" u "off"

[style.text]               # portada, crédito y tarjetas
font = "EB Garamond"       # una fuente instalada en la imagen (o DejaVu Serif, DejaVu Sans)
color = "#f8f1dc"
accent = "#e0b458"         # compositor y texto en inglés
title_size = 100           # tamaños en píxeles de un video de 1080p
composer_size = 48
credit_size = 32

[style.card]
es_size = 42
en_size = 28
width = 460                # ancho máximo
box_color = "#000000"
box_opacity = 0.45         # 0 transparente, 1 opaco
```

### Fondo

`background` es un archivo de imagen (PNG, JPG, WebP…). Se recorta para llenar el video, así que conviene que sea 16:9. La ruta es relativa al archivo que la declara: en `piece.toml`, a la carpeta de la pieza; en `config/pipeline.toml`, a `config/`. Si no existe, es un error.

El fondo por defecto es [`assets/backgrounds/calm.png`](../assets/backgrounds/SOURCE.md): un degradado de lapislázuli a verde azulado, propio y CC0. El repo es público: solo se suben imágenes propias, de dominio público o con licencia libre (CC0, CC-BY, CC-BY-SA), con su fuente y licencia anotadas junto al archivo. Con Docker, la imagen tiene que estar en la carpeta de piezas o en `assets/` (las carpetas montadas).

### Colores de las manos

`hands.left` y `hands.right` definen el color de las notas, las teclas encendidas, los destellos y las partículas de cada mano (las teclas negras salen un poco más oscuras y las partículas, más claras). Para ajustar cada uno por separado se usan las claves de color de MIDIVisualizer: sin sufijo son la mano derecha y con `-1` la izquierda.

### Separación de manos

`hands.split` decide cuándo cada mano tiene su color. Se fija en `config/pipeline.toml` y cada pieza puede cambiarlo en su `piece.toml`:

```toml
[style.hands]
split = "pitch"
```

| Valor | Con partitura | Sin partitura |
| --- | --- | --- |
| `auto` (por defecto) | Según la partitura | No separa: todas las notas con el color `right` |
| `pitch` | Según la partitura | Por altura: debajo del do central, izquierda |
| `off` | No separa (no lee la partitura) | No separa |

- Si la partitura existe pero no se puede usar (ilegible, más de una parte o ninguna nota emparejada), el programa avisa y hace lo mismo que sin partitura.
- Con partitura usable, las notas sin pareja se separan por altura, en `auto` y en `pitch`.
- Un nombre de partitura mal escrito es un error de configuración con cualquier valor.

### Opciones de MIDIVisualizer

Cualquier opción de [MIDIVisualizer 7.3](https://github.com/kosua20/MIDIVisualizer) se escribe en `[style.visualizer]` con su mismo nombre y se pasa tal cual:

```toml
[style.visualizer]
show-particles = false
particles-count = 60
time-scale = 0.4                      # notas más lentas
show-score = true                     # líneas de compás
color-major = [1.0, 0.8, 0.2]         # teclas blancas de la mano derecha
```

- Valores: `true`/`false`, número, texto de una línea o lista de números.
- Una clave que MIDIVisualizer 7.3 no conoce, o un valor del tipo equivocado, es un error que nombra la clave. La lista de opciones sale con:

  ```bash
  docker compose run --rm --entrypoint tini pipeline -- xvfb-run -a MIDIVisualizer --help
  ```

- Las opciones que apuntan a archivos (`notes-major-img-path` y similares) necesitan la ruta dentro del contenedor, sin espacios.
- El programa controla y **rechaza** las que romperían la sincronía, la disposición o la exportación: `preroll`, `postroll`, `bg-img-path`, `show-bg-img`, `scroll-speed`, `scroll-reverse`, `scroll-horizontal`, `loop`, `sets-*`, `colors-per-set`, `filter-*`, `size`, `framerate`, `export`, `format` y las de ventana.
- `keyboard-size`, `time-scale`, `min-key` y `max-key` sí se pueden cambiar; el programa las usa para calcular cuánto tardan en caer las notas y dónde cabe el texto.

### Opciones que trae el canal

`config/pipeline.toml` fija el aspecto por defecto: teclado de 88 teclas en marfil apagado, 20 % del alto, partículas, destellos y brillo; sin pedal, onda ni líneas de compás.

## Texto en pantalla

- **Portada** (los primeros 3.5 s): título, compositor y `Piano: <nombre>`. Desaparece antes de que las primeras notas entren en pantalla.
- **Crédito:** `Piano: <nombre>` pequeño en una esquina superior, fuera de las teclas que toca la pieza. Si no cabe en ninguna, se omite con un aviso.
- **Narración:** ver abajo.

## Narración

Si la carpeta de la pieza tiene `narration.toml`, se muestran tarjetas con texto en español y el inglés debajo.

```toml
[[card]]
start = -3.0        # segundos de la pieza: 0 es la primera nota
end = 7.5
side = "left"       # "left" o "right"
es = "Texto en español."
en = "English text."
```

`validate` revisa: textos no vacíos, máximo 15 caracteres por segundo (sin contar 0.6 s de aparición y salida), una sola tarjeta a la vez, sin claves desconocidas, que ninguna palabra se salga a lo ancho y que el texto no quede demasiado alto. La tarjeta se coloca arriba del teclado y fuera de las teclas que toca la pieza; que ese lado tenga espacio solo se puede revisar cuando el MIDI está. El tamaño del texto se estima, así que conviene revisar las tarjetas con `preview`.

**Dos relojes.** `start` y `end` son segundos de la pieza (0 = primera nota); `preview --at` son segundos del video, que empieza antes con la portada. Segundo del video = segundo de la primera nota en el video + segundo de la pieza. `render` y `preview` imprimen ese valor (`primera nota en 6.700 s`): en el Arabesque, la tarjeta con `start = 8.0` sale en el segundo 14.7 del video.

Una tarjeta que empieza mucho antes de la primera nota (más de lo que tarda en caer, 3.2 s con los valores del canal) alarga la introducción; el programa lo avisa.

El guion del Arabesque está en [guion-arabesque.md](guion-arabesque.md).

## Comandos

```text
piano-video [--config ARCHIVO] <comando> PIEZA [opciones]
```

| Comando | Qué hace |
| --- | --- |
| `validate [--files]` | Revisa configuración, narración, fuente y MIDI. Sin `--files`, una grabación que falta solo se avisa como no revisada; con `--files` es un error |
| `show` | Imprime la configuración final en JSON |
| `preview --at SEGUNDOS` | Guarda `preview.png`: las notas y el texto como se ven en ese segundo del video |
| `render` | Genera `<pieza>.mp4` |
| `upload [--dry-run]` | Sube el video a YouTube ([opciones](youtube.md#4-subir)) |
| `auth` | Autoriza tu canal; no lleva PIEZA ([Subir a YouTube](youtube.md)) |

`render` y `preview` aceptan `--output CARPETA`, `--audio synth|ARCHIVO` y `--audio-offset SEGUNDOS`:

```bash
docker compose run --rm pipeline render pieces/arabesque --audio synth
docker compose run --rm pipeline render pieces/arabesque --audio pieces/arabesque/otra.wav
docker compose run --rm pipeline render pieces/arabesque --audio-offset -1.95
```

Con Docker, la carpeta de `--output` tiene que estar montada: usa una dentro de `output/` o monta la tuya (`docker compose run --rm -v "$PWD/videos:/videos" pipeline render pieces/arabesque --output /videos`, con la carpeta creada antes). Fuera de una carpeta montada es un error, porque el archivo se perdería. Si falla por permisos, ejecuta `export HOST_UID=$(id -u) HOST_GID=$(id -g)` y revisa que la carpeta sea tuya.

La ruta de `--audio` es relativa a la carpeta actual y, con Docker, tiene que estar en una carpeta montada (por ejemplo `pieces/`). Al nombrar otro archivo se ignoran el `audio.offset` y el `audio.scale` de la pieza, que eran de la otra grabación.

## Lo que falta

La carpeta de piezas local se elige con `PIECES_DIR` en `.env` ([Cómo usarlo](uso.md#canciones-en-otra-carpeta)). La cuenta de YouTube se configura como explica [Subir a YouTube](youtube.md). Aquí se agregará la descarga desde Drive cuando exista. Los identificadores y credenciales van fuera del repo (ver [`.env.example`](../.env.example)).
