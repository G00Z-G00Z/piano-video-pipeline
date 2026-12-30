# Librerías y programas

[← Arquitectura](README.md)

## Dependencias de Python (`pyproject.toml`)

| Dependencia | Para qué |
| --- | --- |
| `mido` | Leer y escribir MIDI |
| `numpy` | Alineación de audio |
| `partitura` | Cargar la partitura y la interpretación |
| `parangonar` | Emparejar las dos |
| `google-api-python-client`, `google-auth-oauthlib` | Subir a YouTube y autorizar (solo `upload` y `auth`) |
| `tqdm` | Solo porque `parangonar` la importa sin declararla |

Desarrollo: `pytest`. Construcción: `uv_build`.

## Programas de la imagen

| Programa | Para qué |
| --- | --- |
| MIDIVisualizer 7.3 (compilado, commit fijo) | Fondo, teclado, notas y efectos |
| Xvfb, Mesa y `tini` | Correr MIDIVisualizer sin pantalla ni GPU |
| VirtualGL 3.1.5 (solo imagen `gpu`) | Dibujar con la GPU bajo Xvfb |
| ffmpeg (con libass) | Audio, texto y video |
| FluidSynth y `fluid-soundfont-gm` | Audio sintetizado |
| EB Garamond y DejaVu | Fuentes del texto |
