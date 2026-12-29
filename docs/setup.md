# Mi setup

[← Documentación](README.md)

| Qué | Para qué |
| --- | --- |
| Yamaha Clavinova 835 | Toco y grabo en MIDI |
| Teléfono | Más adelante, video de mis manos |
| Computadora | Desarrollo y pruebas |
| Google Drive | Donde subo las grabaciones, una subcarpeta por pieza |
| n8n (instancia propia) | [Automatización](n8n-drive.md) |
| MuseScore | Ver o corregir partituras y exportarlas a MusicXML |
| Claude | Investigación, guiones, código y edición |

No tengo micrófono, cámara ni experiencia editando video. Por eso todo el video se genera con código.

## Para desarrollar

Necesitas Docker, o Python 3.12+ con [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/G00Z-G00Z/piano-video-pipeline
cd piano-video-pipeline
uv run piano-video validate pieces/arabesque
uv run pytest
```
