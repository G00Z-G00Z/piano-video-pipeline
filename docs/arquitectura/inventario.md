# Inventario de archivos

[← Arquitectura](README.md)

Son los 55 archivos que devolvía `git ls-files` en el commit `009bfe4`, sin contar esta carpeta.

"Uso" significa: **Render** (se usa al generar un video), **Construcción** (Docker o empaquetado), **Desarrollo** (pruebas, CI, git), **Documento** (lo lee una persona) o **Sin uso**.

## Raíz

| Archivo | Para qué | Uso |
| --- | --- | --- |
| `.dockerignore` | Qué no se copia a la imagen (git, `.env`, `output`, `odd`, medios) | Construcción |
| `.env.example` | Plantilla con `DRIVE_INPUT_FOLDER_ID` y `REVIEW_EMAIL` | **Sin uso**: ningún código ni `compose.yaml` lee `.env`. Es para funciones que no existen |
| `.github/workflows/ci.yml` | En GitHub: pruebas, imagen Docker, `validate` del Arabesque y comprobar el soundfont | Desarrollo |
| `.gitignore` | Qué no entra a git | Desarrollo |
| `.python-version` | Versión de Python para uv (3.12) | Desarrollo |
| `CLAUDE.md` | Reglas de trabajo para Claude | Documento |
| `Dockerfile` | Imagen con las herramientas y el programa | Construcción |
| `LICENSE` | Licencia MIT | Documento |
| `README.md` | Portada del repo. También es el `readme` del paquete | Documento y construcción |
| `compose.yaml` | Servicio `pipeline` y carpetas montadas | Desarrollo y render con Docker |
| `pyproject.toml` | Paquete, dependencias y comando `piano-video` | Construcción |
| `uv.lock` | Versiones exactas | Construcción |

## Configuración y datos

| Archivo | Para qué | Uso |
| --- | --- | --- |
| `config/pipeline.toml` | Valores por defecto del canal | Render |
| `themes/calm.toml` | Tema sobrio, el del canal | Render (es la base si la pieza no nombra otro) |
| `themes/vivid.toml` | Tema de color por altura y cielo nocturno | Render (base del Arabesque) |
| `pieces/arabesque/piece.toml` | Datos, modo, estilo y audio de la pieza | Render |
| `pieces/arabesque/score.musicxml` | Partitura: 33 compases, dos pentagramas | Render (manos y pulsos en `tiles`; todo en `score`) |
| `pieces/arabesque/narration.toml` | Seis tarjetas, marcadas como borrador | Render |
| `pieces/arabesque/SOURCE.md` | Origen y licencia de la partitura | Documento |
| `output/.gitkeep` | Mantiene la carpeta `output/` | Desarrollo |

### Claves de configuración

| Clave | ¿Se usa? |
| --- | --- |
| `channel.pianist`, `video.*`, `style.*`, `audio.source`, `audio.soundfont` | Sí |
| `audio.file`, `audio.offset`, `audio.scale` | Sí, con `source = "file"` |
| `piece.title`, `piece.composer`, `piece.midi`, `piece.score` | Sí |
| `text.language` | **No.** Se valida (`config.py:70`) y nada más la lee |
| `text.subtitles` | **No.** Igual (`config.py:71`) |
| `publish.privacy` | **No.** Se valida (`config.py:67`); no hay subida |

El texto de la narración siempre es español con inglés debajo, sin importar `text.*`.

## Código

| Archivo | Líneas | Uso |
| --- | --- | --- |
| `src/piano_video/__init__.py` | 1 | Paquete |
| `src/piano_video/arabesque.py` | 120 | Render (`tiles` con decoración `arabesque`) |
| `src/piano_video/audio.py` | 110 | Render |
| `src/piano_video/audio_sync.py` | 211 | Render (audio de archivo; la clase `AudioAlignment` siempre) |
| `src/piano_video/cli.py` | 102 | Entrada |
| `src/piano_video/config.py` | 134 | Render y validación |
| `src/piano_video/narration.py` | 166 | Render y validación |
| `src/piano_video/night.py` | 188 | Render (`tiles` con decoración `night`; el Arabesque no la usa) |
| `src/piano_video/render.py` | 233 | Render |
| `src/piano_video/score.py` | 183 | Render (`score`; en `tiles` solo `add_note_ids`) |
| `src/piano_video/sync.py` | 83 | Render |
| `src/piano_video/text.py` | 64 | Render |
| `src/piano_video/themes.py` | 260 | Render y validación |
| `src/piano_video/tiles.py` | 739 | Render (`tiles`) |
| `src/piano_video/video.py` | 124 | Render |

Las nueve pruebas (`tests/test_audio.py`, `test_audio_sync.py`, `test_cli.py`, `test_narration.py`, `test_score.py`, `test_sync.py`, `test_themes.py`, `test_tiles.py`, `test_video.py`) son de desarrollo. Ver [Módulos](modulos.md#pruebas).

## Documentos

| Archivo | Para qué | ¿Coincide con el código? |
| --- | --- | --- |
| `docs/README.md` | Índice | Sí |
| `docs/configuracion.md` | Claves y comandos | Casi; ver [observaciones](observaciones.md) |
| `docs/docker.md` | Docker y nube | Sí en lo que se revisó; no se construyó la imagen |
| `docs/guion-arabesque.md` | Borrador del texto en pantalla y fuentes. La tabla repite `narration.toml` | Sí |
| `docs/investigacion.md` | Herramientas evaluadas | Sí |
| `docs/n8n-drive.md` | Diseño de la fase 2 | Es diseño; no hay código |
| `docs/pipeline.md` | Pasos y render | Tiene cifras viejas y salidas que no existen; ver [observaciones](observaciones.md) |
| `docs/plan.md` | Plan y fases | Casillas sin marcar y un riesgo ya desactualizado |
| `docs/setup.md` | Equipo y desarrollo | Sí |
| `odd/tasks/arabesque-poc.md` | Notas de trabajo de la primera prueba | **Restos**: nada lo usa; estado viejo |
| `odd/tasks/arabesque-video-v2.md` | Notas de trabajo de la segunda versión | **Restos**: dice "Not committed" |

## Archivos que no están en git pero el programa espera

- `pieces/arabesque/recording.mid` y `recording.mp3`: la grabación.
- El script que convirtió la partitura a MusicXML (`SOURCE.md` lo menciona; no está en el repo).

## Código sin uso o repetido

**Sin uso en el render:**

- Dependencia `tqdm` (`pyproject.toml:14`): nunca se importa.
- `themes.load_theme` (`themes.py:257`): solo lo llaman las pruebas.
- `ArabesqueSky.floor` (`arabesque.py:36`): se guarda y no se lee.
- Las tres claves de configuración de arriba.

**Lógica repetida:**

| Qué | Dónde |
| --- | --- |
| Puntas de una estrella | `text.py:31` y `arabesque.py:25` |
| Combinar tablas en profundidad | `config.py:37` y `themes.py:222`. `style` se combina primero con uno y luego se reemplaza con el otro |
| Leer un TOML y reportar error | `config.py:27` y `themes.py:249-253` |
| Escalar píxeles de 1080p (`_px`) | `tiles.py:203`, `arabesque.py:47`, `narration.py:95` |
| Encabezado, incluido el texto con letras espaciadas | `tiles.py:258` y `tiles.py:291` |
| Franja de color de las dos manos | `narration.py:126-128` y `narration.py:159-161` |
| Llamar a ffmpeg | `audio.py:57`, `video.py:37` y `video.py:49` |
| Cargar el MIDI con `partitura` | `audio.py:24` y `sync.py:63` |
