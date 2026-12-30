# Módulos

[← Arquitectura](README.md)

Todos están en [`src/piano_video/`](../../src/piano_video/).

## `domain`

| Módulo | Responsabilidad |
| --- | --- |
| `settings` | Modelos (`Piece`, `Style`, `AudioSettings`…) y validación de las tablas TOML ya combinadas |
| `narration` | Tarjetas y sus reglas de lectura |
| `notes` | `Note` y `Pedal`; canal de cada mano |
| `hands` | Asignar mano y soltar una tecla antes de volver a tocarla, para que se vean los dos golpes |
| `timeline` | Tiempo de caída, `preroll`, retraso del audio y duración |
| `alignment` | Dónde cae el MIDI dentro de una grabación |
| `overlay` | Posición de portada, crédito y tarjetas, fuera de las teclas que se tocan |
| `publishing` | Título, descripción y etiquetas para YouTube, y sus límites |
| `errors` | `ConfigError`, `PublishError` |

## `application`

| Módulo | Responsabilidad |
| --- | --- |
| `render` | `RenderPiece`: el caso de uso, para el video completo y para `preview` |
| `publish` | `PublishVideo`: subir un video una sola vez y anotarlo |
| `ports` | Protocolos `Midi`, `Audio`, `HandMatcher`, `Visualizer`, `TextWriter`, `Compositor`, `Uploader`, `UploadLog` |

## `adapters`

| Módulo | Responsabilidad |
| --- | --- |
| `toml_config` | Leer y combinar las capas; comprobar que fondo y partitura existan |
| `midi` | Leer la interpretación y escribir el MIDI que carga MIDIVisualizer (`mido`) |
| `score` | Emparejar partitura e interpretación (`partitura`, `parangonar`) |
| `fluidsynth` | Sintetizar |
| `ffmpeg` | Decodificar, colocar el audio, medir el pico, componer video o cuadro |
| `midivisualizer` | Generar su configuración y ejecutarlo sin pantalla |
| `virtualgl` | GPU opcional: `vglrun`, entorno y comprobación del renderizador |
| `ass` | Escribir el archivo de subtítulos, escapando el texto del usuario |
| `youtube` | Autorizar y subir con las librerías de Google |
| `upload_log` | `output/<pieza>/youtube.json` |
| `process` | Ejecutar programas y reportar su error |

`cli.py` lee los argumentos y une los adaptadores con el caso de uso.

## Pruebas

En [`tests/`](../../tests/); se corren con `docker compose run --rm --build test`.

| Archivo | Qué cubre |
| --- | --- |
| `test_timeline.py`, `test_hands.py`, `test_narration.py`, `test_overlay.py` | Reglas del dominio |
| `test_alignment.py` | Estimación con audio sintético |
| `test_config.py` | Capas y errores de configuración |
| `test_ass.py` | Texto, escapes y tiempos del archivo ASS |
| `test_midivisualizer.py` | Archivo de configuración generado |
| `test_virtualgl.py` | GPU opcional: comando, entorno y renderizador |
| `test_application.py` | El caso de uso con puertos falsos |
| `test_adapters.py` | MIDI de ida y vuelta, errores de herramientas, ganancia |
| `test_cli.py` | Comandos y archivos faltantes |
| `test_publishing.py` | Plantillas, límites, subida única y `--dry-run` |
| `test_youtube.py` | El adaptador con respuestas HTTP simuladas |

Las pruebas no ejecutan MIDIVisualizer, ffmpeg ni Parangonar. El CI hace además un render mínimo real.
