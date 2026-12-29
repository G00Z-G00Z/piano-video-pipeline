# Módulos de Python

[← Arquitectura](README.md)

Todos están en [`src/piano_video/`](../../src/piano_video/). `__init__.py` solo tiene una línea de descripción.

## Entrada y configuración

### `cli.py`

- **Responsabilidad:** leer los argumentos y ejecutar el comando.
- **Funciones:** `main(argv)` define los comandos `validate`, `show`, `render` y `preview`. `_overrides` convierte `--mode`, `--audio` y `--audio-offset` en una capa de configuración. `_render` revisa los archivos, llama a `render.render` y traduce los errores.
- **Entra:** argumentos. **Sale:** mensajes y código 0 o 1.
- **Lo llama:** el comando `piano-video` (`pyproject.toml`). **Llama a:** `config`, `render`.

### `config.py`

- **Responsabilidad:** combinar y validar la configuración.
- **Principal:** `load_piece(carpeta, pipeline_toml, overrides)` devuelve un `Piece` (`directory`, `settings`, `narration`, `theme`). `_validate` revisa video, texto, pieza, canal, audio y privacidad. `missing_files` lista los archivos que faltan. `pianist` devuelve el nombre sin espacios. `ConfigError` es el error.
- **Lo llaman:** `cli`, `render`, `narration` (usa `_read` y `ConfigError`). **Llama a:** `themes`, `narration`.

### `themes.py`

- **Responsabilidad:** el aspecto del modo `tiles`.
- **Principal:** `resolve_style` une el tema con las capas `style`. `parse_theme` valida contra `SCHEMA` y crea `Theme` y `Hand`. `Hand.color(pitch)` da el color de una nota y `Hand.accent` el color de la mano. `merge_style` combina dos capas. `hsv` convierte tono a RGB. `load_theme` carga un tema solo (lo usan las pruebas).
- **Entra:** tablas de estilo y `themes/*.toml`. **Sale:** `Theme`. Error: `StyleError`.
- **Lo llaman:** `config`, `tiles`.

## Orquestación y video

### `render.py`

- **Responsabilidad:** unir todas las piezas. Es el único módulo que conoce el orden del pipeline.
- **Principal:** `render(piece, output_dir, log, at)` devuelve la ruta del `.mp4` o del `.png`. `_prepare_audio` produce el WAV y el `AudioAlignment`. `opening_seconds` calcula cuándo suena la primera nota en `tiles`. `_align_score` alinea partitura y MIDI. `_tiles_frames` y `_score_frames` devuelven el generador de cuadros de cada modo.
- **Lo llama:** `cli`. **Llama a:** `audio`, `audio_sync`, `tiles`, `video`, `score`, `sync`, `text`, `config`.

### `video.py`

- **Responsabilidad:** ffmpeg y el reparto de cuadros.
- **Principal:** `encode` manda cuadros RGB crudos a ffmpeg, escribe en un archivo temporal y lo renombra solo si todo sale bien. `true_peak` mide el pico con el filtro `ebur128`. `gain_for_peak` calcula la ganancia para llegar a −1 dBTP. `frame_count` cuenta cuadros. `run_lengths` agrupa estados iguales seguidos (modo `score`).
- **Lo llama:** `render`. **Llama a:** `ffmpeg`, `audio.stderr_tail`.

## Audio y sincronía

### `audio.py`

- **Responsabilidad:** leer el MIDI y manejar archivos de audio.
- **Principal:** `Note` (inicio, duración, altura, velocidad, id). `read_notes` (con `partitura`). `synthesize` (FluidSynth). `decode` y `read_samples` (ffmpeg). `pad_wav` agrega silencio y fundidos a un WAV de 16 bits. `stderr_tail` recorta mensajes de error.
- **Lo llaman:** `render`, `audio_sync` y `tiles` (por `Note`), `video`.

### `audio_sync.py`

- **Responsabilidad:** hallar dónde cae el MIDI dentro de una grabación.
- **Principal:** `estimate_alignment(muestras, notas)` devuelve `AudioAlignment` (`offset`, `scale`, `confidence`, `windows`, `warnings`), con `to_audio`, `to_midi` y `apply`. Internas: `onset_envelope` (ataques del audio), `_midi_envelope` (ataques del MIDI), `_global_search`, `_window_lag`. Error: `AlignmentError`, que hereda de `ValueError`.
- **Lo llama:** `render`. Solo usa numpy.

### `sync.py`

- **Responsabilidad:** emparejar la partitura con la interpretación.
- **Principal:** `align(xml, midi)` devuelve `Alignment` (`time_map`, conteos y `hands`). `build_time_map` crea el `TimeMap` creciente. Admite una sola parte con dos pentagramas.
- **Lo llama:** `render._align_score`. **Llama a:** `partitura`, `parangonar`.

No confundir: `audio_sync` une **audio y MIDI**; `sync` une **partitura y MIDI**.

## Modo `tiles`

### `tiles.py` (739 líneas, el módulo más grande)

- **Responsabilidad:** dibujar el video de notas cayendo.
- **Funciones sueltas:** `split_hands`, `assign_hands`, `visual_ends` (cuándo termina cada bloque), `fall_seconds`, `key_layout` (posición de las 88 teclas), `_gradient`, `_picture`, `_radial`, `_fade`.
- **Clase `TilesRenderer`:**
  - Capas fijas: `_background`, `_keyboard`, `_header`, `_ornate_header`, `_title_card`, `_credit`, `_cards`.
  - Imágenes pequeñas: `_tile_sprite`, `_lit_key`, `_shine`, `_halo_sprite`, `_bloom_sprite`, `_spark_sprite`, `_beam_sprite`, `_ring_sprite`, `_hit_line`.
  - Por cuadro: `frame`, `frames`, `pressed`, `glow_levels` y las funciones `_draw_*`.
- **Entra:** notas, tamaño, textos, manos, pulsos, `Theme`, tarjetas. **Sale:** arreglos numpy RGB.
- **Lo llaman:** `render`, `narration.free_widths` (usa `key_layout`). **Llama a:** `arabesque`, `night`, `narration`, `text`, `themes`, `audio`.

### `narration.py`

- **Responsabilidad:** las tarjetas de texto de `narration.toml`.
- **Principal:** `load_narration` lee y valida (orden, sin encimarse, máximo 15 caracteres por segundo). `opacity` hace la aparición y salida. `free_widths` mide el espacio libre a cada lado. `wrap` parte líneas. `card_image` dibuja la tarjeta; `_ornate_panel` es su marco en la decoración `arabesque`.
- **Lo llaman:** `config`, `tiles`.

### `night.py`

- **Responsabilidad:** la decoración `night`: luna, nebulosa, aurora, haces, niebla, estrellas y motas.
- **Principal:** `NightSky.bake` (viñeta y luna, una vez) y `NightSky.draw(imagen, t)`.
- **Lo llama:** `tiles`. Hoy la usa el tema `vivid`; el Arabesque la reemplaza con `arabesque`.

### `arabesque.py`

- **Responsabilidad:** la decoración `arabesque`: lacería de estrellas y cenefa trenzada. Es código de dibujo; no tiene relación especial con la pieza.
- **Principal:** `ArabesqueSky.bake` y `ArabesqueSky.draw`, con la misma interfaz que `NightSky`.
- **Lo llama:** `tiles`.

### `text.py`

- **Responsabilidad:** fuentes y dibujos comunes.
- **Principal:** `font` (DejaVu Sans), `serif_font` (EB Garamond o DejaVu Serif), `star_points`, `draw_header` (encabezado del modo `score`).
- **Lo llaman:** `tiles`, `narration`, `render`.

## Modo `score`

### `score.py`

- **Responsabilidad:** grabar la partitura y pintar lo que suena.
- **Principal:** `add_note_ids` (también la usa `tiles` para alinear). `ScoreEngraver` crea las páginas con Verovio; `state` decide página y notas visibles; `svg` pinta notas y compás; `image` pasa el SVG a píxeles. `ActiveNotes` responde qué suena en cada posición. Internas: `_strip` quita el metrónomo y el nombre de la parte; `_staff_box` mide el compás.
- **Lo llama:** `render`. **Llama a:** `verovio`, `lxml`, `cairosvg`, Pillow.

## Pruebas

En [`tests/`](../../tests/). El 2026-12-29, `uv run --locked pytest` dio 98 pruebas aprobadas.

| Archivo | Qué cubre |
| --- | --- |
| `test_audio.py` | `pad_wav` |
| `test_audio_sync.py` | Estimación con audio sintético: desfase, deriva, tomas distintas y silencio |
| `test_cli.py` | Validación, archivos faltantes, opciones de línea de comandos, error de FluidSynth |
| `test_narration.py` | Carga y validación de tarjetas, opacidad, ancho libre |
| `test_score.py` | `add_note_ids` y `ActiveNotes` |
| `test_sync.py` | `TimeMap` y rechazo de partituras con varias partes |
| `test_themes.py` | Capas de estilo, temas, decoraciones, errores de estilo, `preview` |
| `test_tiles.py` | Manos, teclado, encendido de teclas, portada, crédito, tarjetas |
| `test_video.py` | `run_lengths`, `frame_count`, `encode` con un codificador falso, ganancia |

Las pruebas no ejercitan `ScoreEngraver`, una alineación real con Parangonar, FluidSynth real ni una llamada real a ffmpeg para codificar.
