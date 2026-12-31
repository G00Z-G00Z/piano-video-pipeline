# Contrato: la carpeta de una pieza

Es la única entrada del pipeline, igual para la línea de comandos, el [futuro servicio](../../003-servicio-de-render/spec.md) y [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts).

```text
mi-vals/                 # el nombre de la carpeta es el nombre de la salida
├── piece.toml           # opcional si título, compositor y MIDI llegan como argumentos
├── recording.mid        # obligatorio (nombre libre, lo dice piece.midi)
├── recording.mp3        # si audio.source = "file"
├── score.musicxml       # opcional (piece.score)
├── narration.toml       # opcional
└── fondo.jpg            # opcional (style.background)
```

`piece.toml` mínimo:

```toml
[piece]
title = "Título"
composer = "Compositor"
midi = "recording.mid"

[audio]
source = "file"
file = "recording.mp3"
```

Reglas:

- Las rutas son relativas a la carpeta.
- El pipeline ignora los archivos que no conoce. Por eso piano-video-scripts puede guardar ahí su `publish.toml` sin afectar el render.
- Las claves válidas están en [Configuración](../../../docs/configuracion.md).
