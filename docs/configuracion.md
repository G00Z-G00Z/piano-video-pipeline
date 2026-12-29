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
| `audio.soundfont` | Sonido de piano (ruta dentro del contenedor) | ruta a un `.sf2` |
| `text.language` | Idioma del texto en pantalla | código, p. ej. `es` |
| `text.subtitles` | Idioma de los subtítulos | código, p. ej. `en` |
| `publish.privacy` | Visibilidad al subir | `private`, `unlisted`, `public` |

## Datos de la pieza

```toml
[piece]
title = "Arabesque"
composer = "Friedrich Burgmüller"
midi = "recording.mid"          # relativo a la carpeta de la pieza
score = "score.musicxml"        # necesario si video.mode = "score"

[video]                          # opcional: sobrescribe el canal
mode = "tiles"
```

## Lo que falta

Se agregarán aquí, conforme existan, la carpeta de entrada local o de Drive, la cuenta de YouTube y el estilo del texto en pantalla. Los identificadores y credenciales van fuera del repo (ver [`.env.example`](../.env.example)).

## Comandos

```bash
piano-video validate pieces/arabesque          # revisa la configuración
piano-video validate pieces/arabesque --files  # además exige que existan los archivos
piano-video show pieces/arabesque              # configuración final combinada
piano-video render pieces/arabesque            # genera output/arabesque/arabesque.mp4
piano-video render pieces/arabesque --mode tiles --output output/prueba
```

`--mode` sobrescribe `video.mode` solo para esa corrida.
