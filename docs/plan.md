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
    subgraph F2[Fase 2: ETL, otro repo]
        K[configuración y guiones] --> E[descargar, generar, aprobar, subir]
    end
    subgraph F1[Fase 1: este repo]
        C[CLI instalable]
    end
    E -->|carpeta de la pieza| C
    C -->|MP4| E
    E -->|público, tras aprobar| Y[YouTube]
    E -.->|o vía Drive| N[n8n] -.-> Y
```

Este repo solo genera videos, así que sirve a cualquiera que tenga un MIDI, use o no Drive y YouTube. El otro guarda lo mío: configuraciones y guiones, sin videos. Lo que los une es [la carpeta de una pieza](../specs/001-cli-de-video/contracts/carpeta-de-pieza.md) y la CLI. Todo corre primero en local.

## Fases

El detalle y las tareas están en los [specs](../specs/README.md).

### Fase 1: generar videos (este repo)

- [x] Video desde la línea de comandos, en Docker y configurable
- [ ] Pasar la versión con MIDIVisualizer a `main`
- [ ] Dejar el repo solo con lo de video ([tareas](../specs/001-cli-de-video/tasks.md))
- [ ] [CLI instalable](../specs/002-cli-instalable/spec.md)

### Fase 2: ETL de Drive a YouTube ([otro repo](../etl/README.md))

- [x] Código de subida del [PR #1](https://github.com/G00Z-G00Z/piano-video-pipeline/pull/1) pasado a [`etl/`](../etl/README.md)
- [ ] Crear el repo público y mover ahí `etl/`
- [ ] Primera subida real, después de aprobar el video
- [ ] Descarga de grabaciones desde Drive
- [ ] Un comando que haga todo sin repetir lo ya hecho

### Después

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
- **Revisión:** apruebo cada video antes de que se suba; se sube como público.
- **Repo público:** sin credenciales ni datos privados, y solo partituras y soundfonts con licencia que permita compartirlos.
- **Derechos:** empezar con obras de dominio público.

## Por confirmar

1. Nombre del segundo repo (propuesta: `piano-youtube-etl`) y quién lo crea.
2. Si el ETL sube directo a YouTube o deja el video en Drive para que lo suba n8n.
3. Que "CLI instalable" sea un comando que usa Docker por dentro.

## Riesgos

- Si la grabación se aleja mucho de la partitura, el emparejamiento de manos no está probado.
- Falta confirmar con una subida real que YouTube no bloquea como privados los videos subidos por API.
