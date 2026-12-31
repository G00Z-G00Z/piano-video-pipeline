# Plan

[← Documentación](README.md)

## Objetivo

Un portafolio de las piezas que toco que además demuestre que puedo automatizar un canal de YouTube.

- **Para quién:** pianistas y gente que no sabe de piano. Al principio, mi familia.
- **Idioma:** español con subtítulos en inglés.
- **Repertorio:** principalmente clásico.
- **Ritmo:** un video por pieza terminada; idealmente al menos uno al mes.
- **Mi parte:** elegir, tocar, comentar mi práctica y revisar.
- **Parte de Claude:** investigación, guiones, diapositivas, miniaturas, descripciones, calendario, código y edición.

## Diseño: dos piezas separadas

```mermaid
flowchart LR
    D[Drive: grabaciones] --> E
    subgraph F2[Fase 2: piano-video-scripts]
        K[configuración y guiones] --> E[descargar, generar, aprobar, subir]
    end
    subgraph F1[Fase 1: este repo]
        C[CLI instalable]
    end
    E -->|carpeta de la pieza| C
    C -->|MP4| E
    E -->|público, tras confirmar| Y[YouTube]
    E -.->|o vía Drive| N[n8n] -.-> Y
```

Este repo solo genera videos, así que sirve a cualquiera que tenga un MIDI, use o no Drive y YouTube. El otro guarda lo mío: configuraciones y guiones, sin videos. Lo que los une es [la carpeta de una pieza](../specs/001-cli-de-video/contracts/carpeta-de-pieza.md) y la CLI. Todo corre primero en local.

## Fases

El detalle y las tareas están en los [specs](../specs/README.md).

### Fase 1: generar videos (este repo)

- [x] Video desde la línea de comandos, en Docker y configurable
- [x] Pasar la versión con MIDIVisualizer a `main`
- [x] Dejar el repo solo con lo de video ([tareas](../specs/001-cli-de-video/tasks.md))
- [x] [CLI instalable](../specs/002-cli-instalable/spec.md) (falta probarla con GPU)
- [x] [Miniatura automática](../specs/004-miniatura/spec.md) (falta verla con una grabación real)

### Fase 2: de Drive a YouTube ([piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts))

- [x] Crear el repo
- [x] Subir un video ya generado, con confirmación de sí o no (antes [PR #1](https://github.com/G00Z-G00Z/piano-video-pipeline/pull/1))
- [x] Primera subida real, a Drive y a YouTube como privado
- [x] Descarga de grabaciones desde Drive (`fetch`)
- [ ] Un comando que haga todo hasta el video sin repetir lo ya hecho

### Después

- [ ] [Video con pianista](../specs/005-video-con-pianista/spec.md)
- [ ] [API de render](../specs/003-servicio-de-render/spec.md), si hace falta
- [ ] [n8n](n8n-drive.md): detectar grabaciones, pedir comentarios y revisiones por correo
- [ ] Guion redactado por Claude a partir de mis comentarios
- [ ] Las demás piezas que ya sé
- [ ] Reels de Instagram (vertical 9:16)
- [ ] Extras: mis manos, yo a cámara, videos de conceptos, practice vlogs

## Decisiones

- **Partitura:** no se dibuja en el video. Se usa una partitura MusicXML de licencia libre para saber qué mano toca cada nota; sin ella no se separan las manos, salvo que se pida por altura ([`style.hands.split`](configuracion.md#separación-de-manos)).
- **Audio:** el video puede usar el audio grabado (alineado automáticamente con el MIDI) o sintetizar el MIDI. El Arabesque usa la grabación, porque el soundfont libre suena pobre.
- **Render:** en Docker, en mi computadora. La nube y una API se verán después.
- **Revisión:** apruebo cada publicación (confirmación de sí o no, o `--yes`). Por defecto va a mi Drive; a YouTube sube como privado salvo que pida otra cosa.
- **Repo público:** sin credenciales ni datos privados, y solo partituras y soundfonts con licencia que permita compartirlos.
- **Derechos:** empezar con obras de dominio público.

## Riesgos

- Si la grabación se aleja mucho de la partitura, el emparejamiento de manos no está probado.
- Falta confirmar que un video subido por API se puede publicar.
