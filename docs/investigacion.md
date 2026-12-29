# Investigación de herramientas

[← Documentación](README.md)

Hecha el 2026-12-29. **Nada está probado todavía**, y buena parte viene de fuentes de terceros.

## Videos a partir de MIDI

| Herramienta | Qué hace | Nota |
| --- | --- | --- |
| [Verovio](https://pypi.org/project/verovio) + [Parangonar](https://github.com/sildater/parangonar) | Partitura sincronizada con la grabación | No encontré un script que lo haga completo; hay que armarlo |
| [Neothesia](https://builtwithrust.com/projects/neothesia) | Notas cayendo, MIDI a MP4 sin ventana | Primera opción para `tiles` |
| [midi-to-video](https://github.com/gokseloral/midi-to-video) | Python, notas cayendo + audio | Fácil de modificar |
| [notefall](https://github.com/Suma-Udd/notefall) | Notas cayendo con ffmpeg | Alternativa |

## Edición automatizable

| Herramienta | Para qué | Licencia |
| --- | --- | --- |
| ffmpeg | Unir video y audio, subtítulos, recorte vertical | LGPL/GPL |
| MoviePy | Componer en Python (más lento que ffmpeg) | MIT |
| Remotion | Plantillas de texto en React | Gratis para individuos |
| Manim | Animaciones para videos de conceptos | MIT |

Para la prueba de concepto: Python + ffmpeg. Remotion solo si las plantillas de texto se quedan cortas.

## Partituras

MusicXML es el formato fuente por ser el más compatible con código. MuseScore se usa a mano para corregir y exportar; no entra en el render porque su línea de comandos ha tenido [fallas](https://musescore.org/en/node/340436).
