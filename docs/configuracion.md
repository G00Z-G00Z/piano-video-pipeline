# Configuración

[← Documentación](README.md)

Todo se puede escribir en TOML o dar como argumento. De menor a mayor prioridad:

1. [`config/pipeline.toml`](../config/pipeline.toml): valores de fábrica, dentro de la imagen.
2. `--config ARCHIVO`: la configuración de tu canal.
3. `PIEZA/piece.toml` (opcional): datos de la pieza.
4. Argumentos.

Las tablas se combinan clave por clave; gana la capa de abajo en la lista. Una ruta escrita en un TOML es relativa a ese archivo; una escrita como argumento, a la carpeta actual. Una sección o clave desconocida es un error (menos dentro de `[style.visualizer]`, ver [abajo](#opciones-de-midivisualizer)). `show` imprime el resultado.

## Argumentos

| Argumento | Clave TOML |
| --- | --- |
| `--title`, `--composer` | `piece.title`, `piece.composer` |
| `--midi`, `--score` | `piece.midi`, `piece.score` |
| `--narration ARCHIVO` | en lugar de `PIEZA/narration.toml` |
| `--pianist` | `channel.pianist` |
| `--audio synth\|ARCHIVO`, `--audio-offset` | `audio.source` y `audio.file`, `audio.offset` |
| `--background` | `style.background` |
| `--speed` | `style.visualizer.time-scale` (menor = más lento) |
| `--hands auto\|pitch\|smart\|off` | `style.hands.split` |
| `--left-color`, `--right-color` | `style.hands.left`, `style.hands.right` |
| `--font` | `style.text.font` |
| `--width`, `--height`, `--fps` | `video.*` |
| `--set CLAVE=VALOR` (repetible) | cualquier clave |

`--set` lee el valor como TOML y, si no lo es, como texto: `--set video.fps=30`, `--set style.text.color=#ffffff`, `--set "style.visualizer.color-bg=[0, 0, 0]"`. Si una clave llega por `--set` y por su argumento, gana el argumento. Al nombrar otro audio (`--audio ARCHIVO`) se ignoran el `audio.offset` y el `audio.scale` de los archivos, que eran de la otra grabación.

## Canal, video y audio

| Clave | Qué controla | Valores |
| --- | --- | --- |
| `channel.pianist` | Quién toca: portada y crédito de la esquina | texto de una línea, hasta 60 caracteres; `""` lo quita |
| `video.width`, `video.height` | Tamaño del video | enteros positivos pares |
| `video.fps` | Cuadros por segundo | entero positivo |
| `audio.source` | De dónde sale el sonido | `synth` (FluidSynth desde el MIDI) o `file` (audio grabado) |
| `audio.soundfont` | Sonido de piano para `synth` | ruta a un `.sf2` (de fábrica, el de la imagen) |
| `audio.file` | Audio para `file`, relativo a la carpeta de la pieza | mp3, wav o lo que lea ffmpeg |
| `audio.offset` | Opcional: segundo del audio donde cae el segundo 0 del MIDI; si está, no se estima | número (puede ser negativo) |
| `audio.scale` | Opcional, solo junto a `offset`: segundos de audio por segundo de MIDI | número positivo |

## Cómo se produce el video

No cambian cómo se ve, solo cuánto tarda.

```toml
[render]
frames = "pipe"    # "pipe" o "png"
preset = "medium"  # preset de x264
encoder = "x264"   # "x264" o "nvenc"
nvenc_cq = 23      # solo NVENC
```

| Clave | Qué controla | Valores |
| --- | --- | --- |
| `render.frames` | Cómo llegan los cuadros de MIDIVisualizer a ffmpeg | `pipe` (de fábrica): crudos, directo y sin disco temporal. `png`: un PNG por cuadro en disco; mucho más lento, sirve para revisar cuadros |
| `render.preset` | Preset de x264 | de `ultrafast` a `veryslow`; de fábrica `medium`. Uno más rápido ahorra tiempo y comprime menos (con el mismo CRF 18 cambian el tamaño y un poco la calidad) |
| `render.encoder` | Quién codifica el H.264 | `x264` (de fábrica, en la CPU) o `nvenc` (en la GPU NVIDIA; pide `--gpu nvidia`). NVENC es más rápido y, a la misma calidad, el archivo pesa casi el doble ([medidas](uso.md#x264-contra-nvenc)) |
| `render.nvenc_cq` | Calidad de NVENC | entero de 1 a 51, de fábrica 23; menor es mejor y pesa más. `render.preset` no aplica a NVENC |

`preview` siempre usa PNG.

> `render.encoder` y `render.nvenc_cq` todavía **no están publicados**: están en `main`, pero no en la 0.5.0, que rechaza las dos claves como desconocidas. [Cómo usarlas antes](uso.md#x264-contra-nvenc).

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
split = "auto"             # "auto", "pitch", "smart" u "off"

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

`background` es un archivo de imagen (PNG, JPG, WebP…). Se recorta para llenar el video, así que conviene que sea 16:9. La ruta es relativa al archivo que la declara: en `piece.toml`, a la carpeta de la pieza; en un archivo de `--config`, a su carpeta. Si no existe, es un error.

El fondo por defecto es [`assets/backgrounds/calm.png`](../assets/backgrounds/SOURCE.md): un degradado de lapislázuli a verde azulado, propio y CC0. El repo es público: solo se suben imágenes propias, de dominio público o con licencia libre (CC0, CC-BY, CC-BY-SA), con su fuente y licencia anotadas junto al archivo. La imagen tiene que estar en una carpeta que el comando vea ([carpetas](uso.md#carpetas-que-ve-el-comando)).

### Colores de las manos

`hands.left` y `hands.right` definen el color de las notas, las teclas encendidas, los destellos y las partículas de cada mano (las teclas negras salen un poco más oscuras y las partículas, más claras). Para ajustar cada uno por separado se usan las claves de color de MIDIVisualizer: sin sufijo son la mano derecha y con `-1` la izquierda.

### Separación de manos

`hands.split` decide cuándo cada mano tiene su color. Se fija en tu configuración de canal y cada pieza puede cambiarlo en su `piece.toml`:

```toml
[style.hands]
split = "pitch"
```

| Valor | Con partitura | Sin partitura |
| --- | --- | --- |
| `auto` (por defecto) | Según la partitura | No separa: todas las notas con el color `right` |
| `pitch` | Según la partitura | Por altura: debajo del do central, izquierda |
| `smart` | Según la partitura; las notas sin pareja se estiman | Estima la mano de cada nota con lo tocado |
| `off` | No separa (no lee la partitura) | No separa |

- Si la partitura existe pero no se puede usar (ilegible, más de una parte o ninguna nota emparejada), el programa avisa y hace lo mismo que sin partitura.
- Con partitura usable, las notas sin pareja se separan por altura en `auto` y en `pitch`, y se estiman en `smart`.
- Un nombre de partitura mal escrito es un error de configuración con cualquier valor.

`smart` usa solo lo tocado (cuándo empieza y cuánto dura cada nota, y su altura). Agrupa las notas que suenan a la vez y elige dónde cortar entre izquierda y derecha, cuidando que cada mano se abra poco (sobre todo, no más de una octava), se mueva poco, respete las teclas que sigue sosteniendo y, con poco peso, se quede en su registro. Es una estimación: revisa el video antes de publicarlo. Cómo funciona y cómo se mide: [spec 006](../specs/006-manos-smart/spec.md).

Con partituras como referencia (notas tomadas de la partitura, no de una grabación), las notas en la mano equivocada fueron:

| Pieza | `pitch` | `smart` |
| --- | --- | --- |
| Arabesque (480 notas, edición real) | 188 | 4 |
| Ballade (860 notas, asignación propia) | 108 | 2 |

Los pesos de `smart` se ajustaron mirando esas dos piezas. En cinco que no se usaron para ajustar, el error fue de 1 a 9 % en Joplin, Mozart y Chopin, y de 26 a 53 % en Schoenberg ([detalle](../specs/006-manos-smart/spec.md#cómo-se-mide-en-una-pieza-nueva)).

### Correcciones a mano

Si un pasaje sale mal, se corrige en el `piece.toml` con una o más secciones:

```toml
[[style.hands.section]]
start = 12.0   # segundos de la pieza: 0 es la primera nota (como en las tarjetas)
end = 15.5     # la nota que empieza justo aquí ya no entra
split = 55     # nota MIDI (60 = do central): debajo, izquierda; desde ella, derecha
```

Mandan sobre lo que haya decidido cualquier modo, incluida la partitura, salvo con `off`. No se pueden traslapar. `split = 0` da todo a la derecha y `split = 128`, todo a la izquierda.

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

## Miniatura

El título, el compositor y `Piano: <nombre>` (si hay pianista) se ponen sobre el momento con más notas en pantalla. No tiene claves propias: usa `style.text` (fuente y colores) y sus tamaños, aumentados para leerse en un teléfono (el título 1.5 veces; un título largo se reduce hasta caber en 3 líneas). Las notas, colores, manos y fondo son los del video. Siempre mide 1280×720, aunque el video tenga otro tamaño. Detalle en el [spec](../specs/004-miniatura/spec.md).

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
piano-video setup [--gpu nvidia|intel] [--source RUTA_O_URL]
piano-video <comando> PIEZA [opciones]
piano-video --version
```

| Comando | Qué hace |
| --- | --- |
| `validate [--files]` | Revisa configuración, narración, fuente y MIDI. Sin `--files`, una grabación que falta solo se avisa como no revisada; con `--files` es un error |
| `show` | Imprime la configuración final en JSON |
| `preview --at SEGUNDOS` | Guarda `preview.png`: las notas y el texto como se ven en ese segundo del video |
| `render` | Genera `<pieza>.mp4` y la miniatura `<pieza>.jpg` |
| `thumbnail` | Genera solo `<pieza>.jpg`; necesita el MIDI, no el audio |

`render`, `preview` y `thumbnail` aceptan además `--output CARPETA` y `--gpu nvidia|intel`. Todos aceptan `--json`, `--verbose` y `--mount CARPETA`. Instalación y ejemplos: [Cómo usarlo](uso.md).
