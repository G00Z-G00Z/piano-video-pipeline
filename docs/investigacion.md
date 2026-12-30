# Investigación de herramientas

[← Documentación](README.md)

Hecha el 2026-12-29. Buena parte viene de fuentes de terceros.

## Videos a partir de MIDI

| Herramienta | Qué hace | Nota |
| --- | --- | --- |
| [MIDIVisualizer](https://github.com/kosua20/MIDIVisualizer) | Notas cayendo con fondo y efectos, exporta sin ventana con Xvfb | **Elegido**: dibuja el video |
| [Parangonar](https://github.com/sildater/parangonar) | Empareja partitura e interpretación | En uso para separar las manos |
| [Verovio](https://pypi.org/project/verovio) | Grabado de partituras | Se usó en una versión anterior; ya no |
| [Neothesia](https://builtwithrust.com/projects/neothesia) | Notas cayendo, MIDI a MP4 sin ventana | Alternativa |
| [midi-to-video](https://github.com/gokseloral/midi-to-video) | Python, notas cayendo + audio | Alternativa |
| [notefall](https://github.com/Suma-Udd/notefall) | Notas cayendo con ffmpeg | Alternativa |

## Edición automatizable

| Herramienta | Para qué | Licencia |
| --- | --- | --- |
| ffmpeg | Unir video y audio, texto con libass, recorte vertical | LGPL/GPL |
| MoviePy | Componer en Python (más lento que ffmpeg) | MIT |
| Remotion | Plantillas de texto en React | Gratis para individuos |
| Manim | Animaciones para videos de conceptos | MIT |

El texto va con ffmpeg y libass. Remotion solo si las plantillas de texto se quedan cortas.

## Partituras

MusicXML es el formato fuente por ser el más compatible con código. MuseScore se usa a mano para corregir y exportar; no entra en el render porque su línea de comandos ha tenido [fallas](https://musescore.org/en/node/340436).
