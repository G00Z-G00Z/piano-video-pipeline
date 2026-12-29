# Arquitectura: cómo está hoy

[← Documentación](../README.md)

Estos documentos describen el código tal como está en el commit `009bfe4`. No proponen cambios.

## La idea en una página

El repo convierte la grabación MIDI de una pieza de piano en un video `.mp4`. Es un programa de línea de comandos en Python llamado `piano-video`.

**Qué entra:**

- `config/pipeline.toml`: valores por defecto de todos los videos.
- `themes/<nombre>.toml`: el aspecto visual de partida.
- `pieces/<pieza>/`: `piece.toml`, la partitura MusicXML, `narration.toml` (opcional), el MIDI y, si se usa, el audio grabado. El MIDI y el audio no están en git.

**Qué pasa:**

1. Se combinan los archivos TOML y las opciones de la línea de comandos, y se validan.
2. Se leen las notas del MIDI.
3. Se prepara el audio: FluidSynth sintetiza el MIDI, o ffmpeg decodifica una grabación y el código calcula dónde cae el MIDI dentro de ella.
4. Se dibujan los cuadros del video en uno de dos modos:
   - `tiles`: notas que caen sobre un teclado. Es un dibujante propio hecho con Pillow y numpy. Es el que usa el Arabesque.
   - `score`: la partitura grabada por Verovio, con las notas que suenan en rojo.
5. ffmpeg recibe los cuadros por una tubería y los une con el audio.

**Qué sale:** `output/<pieza>/<pieza>.mp4`, o `output/<pieza>/preview.png` con el comando `preview`.

**Qué todavía no existe en el código:** descarga desde Drive, subida a YouTube, miniatura, archivo de subtítulos y n8n.

## Dónde está cada cosa

```text
src/piano_video/   el programa (15 módulos)
config/            valores por defecto del canal
themes/            aspectos visuales (calm, vivid)
pieces/arabesque/  la única pieza
tests/             pruebas con pytest
docs/              documentación
odd/tasks/         notas de trabajo de las sesiones que construyeron el repo
```

Los módulos se agrupan así:

| Grupo | Módulos |
| --- | --- |
| Entrada y configuración | `cli`, `config`, `themes` |
| Orquestación y video | `render`, `video` |
| Audio y sincronía | `audio`, `audio_sync`, `sync` |
| Modo `tiles` | `tiles`, `narration`, `night`, `arabesque`, `text` |
| Modo `score` | `score` |

## Índice

| Documento | Contenido |
| --- | --- |
| [Cómo correrlo](uso.md) | Comandos, opciones reales y requisitos |
| [Flujos](flujos.md) | Diagramas: pipeline, dependencias, cuadros, audio, configuración y otros |
| [Módulos](modulos.md) | Qué hace cada módulo de Python y cada prueba |
| [Inventario](inventario.md) | Cada archivo del repo y si se usa |
| [Código propio y librerías](librerias.md) | Qué está hecho a mano y qué viene de fuera |
| [Observaciones](observaciones.md) | Cosas raras o frágiles, con archivo y línea |
