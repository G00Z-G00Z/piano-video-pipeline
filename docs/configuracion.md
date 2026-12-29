# Configuración

[← Documentación](README.md)

Todo se escribe en TOML:

1. [`config/pipeline.toml`](../config/pipeline.toml): valores por defecto del canal, incluido el estilo de todas las canciones.
2. `pieces/<pieza>/piece.toml`: datos de la pieza. Puede sobrescribir cualquier valor por defecto.

El estilo tiene además una capa base, los temas de [`themes/`](../themes/) ([Estilo](#estilo)).

## Valores del canal

| Clave | Qué controla | Valores |
| --- | --- | --- |
| `channel.pianist` | Quién toca: aparece en la portada, en el crédito de la esquina y al final. Cada pieza puede cambiarlo | texto de una línea, hasta 60 caracteres; `""` quita el crédito |
| `video.width`, `video.height`, `video.fps` | Formato de salida | enteros positivos |
| `video.mode` | Qué se ve | `score` (partitura) o `tiles` (notas cayendo) |
| `style.theme` y el resto de `style` | Aspecto del modo `tiles` | ver [Estilo](#estilo) |
| `audio.source` | De dónde sale el sonido | `synth` (FluidSynth desde el MIDI) o `file` (audio grabado) |
| `audio.soundfont` | Sonido de piano para `synth` (ruta dentro del contenedor) | ruta a un `.sf2` |
| `audio.file` | Audio para `file`, relativo a la carpeta de la pieza | mp3, wav o lo que lea ffmpeg |
| `audio.offset` | Opcional: segundo del audio donde cae el segundo 0 del MIDI; si está, no se estima | número (puede ser negativo) |
| `audio.scale` | Opcional, solo junto a `offset`: segundos de audio por segundo de MIDI | número positivo, 1.0 por defecto |
| `text.language` | Idioma del texto en pantalla | código, p. ej. `es` |
| `text.subtitles` | Idioma de los subtítulos | código, p. ej. `en` |
| `publish.privacy` | Visibilidad al subir | `private`, `unlisted`, `public` |

## Datos de la pieza

```toml
[piece]
title = "Arabesque"
composer = "Friedrich Burgmüller"
midi = "recording.mid"          # relativo a la carpeta de la pieza
score = "score.musicxml"        # necesario si video.mode = "score"; en "tiles" separa las manos

[video]                          # opcional: sobrescribe el canal
mode = "tiles"

[style]                          # opcional: aspecto propio (ver Estilo)
theme = "vivid"

[audio]                          # opcional: audio grabado en vez de sintetizado
source = "file"
file = "recording.mp3"           # no va en git
```

## Estilo

Solo afecta al modo `tiles`. Se arma por capas; cada una sobrescribe únicamente lo que nombra:

1. `themes/<nombre>.toml`: un aspecto completo. El nombre lo da `theme`.
2. `[style]` en `config/pipeline.toml`: el estilo por defecto de **todas** las canciones.
3. `[style]` en `pieces/<pieza>/piece.toml`: lo propio de una canción.
4. La línea de comandos (hoy no tiene opciones de estilo).

Lo que se ponga en la capa 2 también se aplica a las piezas que elijan otro tema.

### Estilo por defecto

El canal usa `theme = "calm"`, sin más cambios.

| Tema | Fondo | Decoración | Notas | Efectos | Línea |
| --- | --- | --- | --- | --- | --- |
| `calm` | degradado oscuro | ninguna | un color por mano | sobrios | violeta fija |
| `vivid` | degradado violeta | cielo nocturno | un color por altura | todos | arcoíris |

Para crear otro tema, copia uno de `themes/` con otro nombre.

### Claves

| Clave | Qué controla | Valores |
| --- | --- | --- |
| `decoration` | Dibujo sobre el fondo | `"none"`, `"night"` (luna, aurora, estrellas) o `"arabesque"` (lacería tenue de estrellas de ocho puntas y una cenefa entrelazada arriba, con título y tarjetas en marfil y dorado) |
| `decoration_strength` | Opcional: cuánto se ve la decoración (no afecta al título ni a las tarjetas) | 0 (oculta) a 1; si falta, 0.5 en `arabesque` y 1 en `night` |
| `hit_line` | Línea sobre el teclado | `"rainbow"`, un color `"#rrggbb"` o `"off"`; con `key_halo` la línea brilla |
| `hands.right`, `hands.left`: `colors` | Color de las notas de cada mano | lista de colores: uno es fijo, varios forman un degradado por altura |
| `hands.*.hue` | Alternativa a `colors`: barrido de tono | `[tono_inicial, tono_final]` en grados |
| `hands.*.range` | Alturas donde empieza y termina el degradado | `[nota_baja, nota_alta]` en números MIDI; obligatorio si hay degradado |
| `hands.*.accent` | Opcional: color de la mano en el título, las tarjetas y la barra de avance | `"#rrggbb"` |
| `background.top`, `background.bottom` | Degradado del fondo | `"#rrggbb"` |
| `background.image` | Opcional: imagen de fondo en vez del degradado | archivo dentro de la carpeta de la pieza; `""` para ninguna |
| `background.dim` | Opcional: cuánto se oscurece la imagen | 0 a 1 |
| `effects.sparks`, `effects.spark_life` | Chispas por nota y su duración | 0 a 80 (0 las apaga); 0.1 a 3 segundos |
| `effects.glow`, `effects.glow_size` | Brillo de las notas que caen | 0 a 1 (0 lo apaga); 1 a 40 |
| `effects.key_halo` | Teclas con brillo, halo, resplandor al soltar, borde en las notas y estelas | `true` o `false` |
| `effects.beams` | Haces de luz sobre las teclas | `true` o `false` |
| `effects.rings` | Ondas en cada golpe | `true` o `false` |

`validate` rechaza las claves que no existen, los colores mal escritos y los valores fuera de rango.

### Configurar una canción nueva

1. Crea la carpeta `pieces/<pieza>/` con `piece.toml` y sus archivos ([datos de la pieza](#datos-de-la-pieza)).
2. Sin `[style]` usa el estilo del canal. Para darle el suyo, parte de un tema y cambia lo que haga falta:

```toml
[style]
theme = "vivid"
decoration = "none"
hit_line = "#ffd27a"

[style.hands.right]
colors = ["#ffb000", "#ffe27a"]
range = [62, 90]

[style.hands.left]
colors = ["#14dcc8"]

[style.background]
image = "fondo.jpg"      # dentro de pieces/<pieza>/
dim = 0.5

[style.effects]
sparks = 12
rings = false
```

3. Revisa y mira un cuadro antes de renderizar todo:

```bash
docker compose run --rm pipeline validate pieces/<pieza> --files
docker compose run --rm pipeline preview pieces/<pieza> --at 20   # output/<pieza>/preview.png
```

`--at` es el segundo del video. El repo es público: solo se suben imágenes de dominio público o con licencia libre (CC0, CC-BY, CC-BY-SA), con su fuente y licencia anotadas junto al archivo.

El Arabesque es un ejemplo completo: [`piece.toml`](../pieces/arabesque/piece.toml).

La tipografía y colores del título y las tarjetas, el teclado y los tiempos todavía no se configuran. El texto de la narración va en `narration.toml`.

## Créditos

En el modo `tiles` el video empieza con una portada de 3.5 s (título, compositor y `Piano: <nombre>`) que se desvanece antes de que caigan las primeras notas. El audio se atrasa lo necesario, así que sigue sincronizado. Mientras suena la pieza queda un crédito pequeño en una esquina superior, fuera de las teclas que toca; si la pieza ocupa casi todo el teclado y no cabe, se omite con un aviso. Al final vuelve el título con el nombre. En modo `score` no hay portada: el nombre va junto al compositor.

Para otra persona en una pieza, o para no poner nombre:

```toml
[channel]
pianist = "Otro Nombre"   # "" = sin crédito
```

## Narración

Si la carpeta de la pieza tiene `narration.toml`, el modo `tiles` muestra tarjetas a los lados con texto en español y el inglés debajo. Sin el archivo no hay narración; en modo `score` se ignora.

```toml
[[card]]
start = -3.0        # segundos de la pieza: 0 es la primera nota
end = 7.5
side = "left"       # "left" o "right"
es = "Texto en español."
en = "English text."
```

Reglas que revisa `validate`: textos no vacíos, máximo 15 caracteres por segundo (sin contar 0.6 s de aparición y salida) y una sola tarjeta a la vez. Al renderizar, la tarjeta se coloca fuera de las teclas que toca la pieza; si ese lado no tiene espacio, el render falla y hay que usar el otro.

El guion del Arabesque está en [guion-arabesque.md](guion-arabesque.md).

## Lo que falta

Se agregarán aquí, conforme existan, la carpeta de entrada local o de Drive, y la cuenta de YouTube. Los identificadores y credenciales van fuera del repo (ver [`.env.example`](../.env.example)).

## Comandos

```bash
piano-video validate pieces/arabesque          # revisa la configuración
piano-video validate pieces/arabesque --files  # además exige que existan los archivos
piano-video show pieces/arabesque              # configuración final combinada
piano-video render pieces/arabesque            # genera output/arabesque/arabesque.mp4
piano-video preview pieces/arabesque --at 20   # un solo cuadro: output/arabesque/preview.png
piano-video render pieces/arabesque --mode tiles --output output/prueba
```

`--mode`, `--audio` y `--audio-offset` sobrescriben la configuración solo para esa corrida:

```bash
piano-video render pieces/arabesque --audio synth                 # sintetiza el MIDI
piano-video render pieces/arabesque --audio pieces/arabesque/otra.wav
piano-video render pieces/arabesque --audio-offset -1.95          # desfase manual
```

La ruta de `--audio` es relativa a la carpeta actual. Con Docker, el archivo tiene que estar en una carpeta montada (por ejemplo `pieces/`).
