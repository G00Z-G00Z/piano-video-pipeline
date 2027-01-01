# Módulos

[← Arquitectura](README.md)

Todos están en [`src/piano_video/`](../../src/piano_video/).

## `domain`

| Módulo | Responsabilidad |
| --- | --- |
| `settings` | Modelos (`Piece`, `Style`, `AudioSettings`…) y validación de las tablas TOML ya combinadas |
| `narration` | Tarjetas y sus reglas de lectura |
| `notes` | `Note` y `Pedal`; canal de cada mano |
| `hands` | Asignar mano (por altura o estimada), aplicar las correcciones a mano y soltar una tecla antes de volver a tocarla, para que se vean los dos golpes |
| `timeline` | Tiempo de caída, `preroll`, retraso del audio y duración |
| `alignment` | Dónde cae el MIDI dentro de una grabación |
| `overlay` | Posición de portada, crédito y tarjetas, fuera de las teclas que se tocan |
| `thumbnail` | Momento de la miniatura y tamaño de su texto |
| `visualizer` | Las opciones válidas de MIDIVisualizer 7.3 y sus tipos |
| `output` | Si la salida queda en una carpeta montada |
| `errors` | `ConfigError`, `MissingFile` |

## `application`

| Módulo | Responsabilidad |
| --- | --- |
| `render` | `RenderPiece`: el caso de uso, para el video completo, `preview` y la miniatura; devuelve `RenderResult` |
| `thumbnail` | Dibujar y componer la miniatura |
| `check` | Revisar antes de dibujar: MIDI sin notas, texto que no cabe |
| `ports` | Protocolos `Midi`, `Audio`, `HandMatcher`, `Visualizer`, `TextWriter`, `Compositor`, y `RawFrames` para los cuadros por tubería |

## `adapters`

| Módulo | Responsabilidad |
| --- | --- |
| `toml_config` | Leer y combinar las capas y `--set`; comprobar que fondo y partitura existan |
| `midi` | Leer la interpretación y escribir el MIDI que carga MIDIVisualizer (`mido`) |
| `score` | Emparejar partitura e interpretación (`partitura`, `parangonar`) |
| `fluidsynth` | Sintetizar |
| `ffmpeg` | Decodificar, colocar el audio, medir el pico, componer video, cuadro o miniatura |
| `midivisualizer` | Generar su configuración y ejecutarlo sin pantalla, a PNG o por tubería |
| `virtualgl` | GPU opcional: `vglrun`, entorno y comprobación del renderizador |
| `ass` | Escribir el archivo de subtítulos, escapando el texto del usuario |
| `fonts` | Qué fuentes encuentra libass |
| `container` | Qué carpetas están montadas |
| `process` | Ejecutar programas y reportar su error |

`arguments.py` define la línea de comandos y la convierte en la última capa de configuración; `cli.py` une los adaptadores con el caso de uso, da la salida `--json` y los códigos de salida.

## El comando instalado

En [`launcher/src/piano_video_launcher/`](../../launcher/src/piano_video_launcher/), un proyecto aparte y sin dependencias. No conoce la configuración ni genera video: monta carpetas y corre la imagen.

| Módulo | Responsabilidad |
| --- | --- |
| `command` | De los argumentos a `docker run`: qué rutas montar (sin ejecutar nada) |
| `host` | Preguntar a Docker y detectar la GPU |
| `cli` | `setup`, correr el contenedor, señales y códigos de salida |

## Pruebas

En [`tests/`](../../tests/); se corren con `docker compose run --rm --build test`.

| Archivo | Qué cubre |
| --- | --- |
| `test_timeline.py`, `test_hands.py`, `test_narration.py`, `test_overlay.py` | Reglas del dominio |
| `test_thumbnail.py` | Momento y tamaño del texto de la miniatura |
| `test_alignment.py` | Estimación con audio sintético |
| `test_config.py` | Capas y errores de configuración |
| `test_ass.py` | Texto, escapes y tiempos del archivo ASS |
| `test_midivisualizer.py` | Archivo de configuración generado |
| `test_stream.py` | Cuadros por tubería: de MIDIVisualizer a ffmpeg y sus fallos |
| `test_virtualgl.py` | GPU opcional: comando, entorno y renderizador |
| `test_application.py` | El caso de uso con puertos falsos |
| `test_adapters.py` | MIDI de ida y vuelta, errores de herramientas, ganancia |
| `test_cli.py` | Comandos y archivos faltantes |
| `test_checks.py` | Revisiones previas: salida, fuente, MIDI, opciones de MIDIVisualizer |
| `test_arguments.py` | Capas, argumentos, `--json` y códigos de salida |
| `test_launcher.py` | Montajes, `docker run`, GPU, errores del comando instalado y versión única |

Las pruebas no ejecutan MIDIVisualizer, ffmpeg ni Parangonar. El CI hace además un render mínimo real.
