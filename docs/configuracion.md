# Configuración

[← Documentación](README.md)

Hay dos niveles, ambos en TOML:

1. [`config/pipeline.toml`](../config/pipeline.toml): valores por defecto del canal.
2. `pieces/<pieza>/piece.toml`: datos de la pieza. Puede sobrescribir cualquier valor por defecto.

## Valores del canal

| Clave | Qué controla | Valores |
| --- | --- | --- |
| `video.width`, `video.height`, `video.fps` | Formato de salida | enteros positivos |
| `video.mode` | Qué se ve | `score` (partitura) o `tiles` (notas cayendo) |
| `style.theme` | Aspecto del modo `tiles` | `calm` (sobrio, por defecto) o `vivid` (colores por nota, teclas con halo y cielo nocturno) |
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

[style]                          # opcional: tema del modo tiles
theme = "vivid"

[audio]                          # opcional: audio grabado en vez de sintetizado
source = "file"
file = "recording.mp3"           # no va en git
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
piano-video render pieces/arabesque --mode tiles --output output/prueba
```

`--mode`, `--audio` y `--audio-offset` sobrescriben la configuración solo para esa corrida:

```bash
piano-video render pieces/arabesque --audio synth                 # sintetiza el MIDI
piano-video render pieces/arabesque --audio pieces/arabesque/otra.wav
piano-video render pieces/arabesque --audio-offset -1.95          # desfase manual
```

La ruta de `--audio` es relativa a la carpeta actual. Con Docker, el archivo tiene que estar en una carpeta montada (por ejemplo `pieces/`).
