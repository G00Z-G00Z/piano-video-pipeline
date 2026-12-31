# Contrato de la miniatura

El comando y sus opciones están en [el contrato de la CLI](../../002-cli-instalable/contracts/cli.md); aquí, lo que sale.

```text
piano-video render    PIEZA [opciones]   # <pieza>.mp4 y <pieza>.jpg
piano-video thumbnail PIEZA [opciones]   # solo <pieza>.jpg
```

## Archivo

| | |
| --- | --- |
| Nombre | `<carpeta de la pieza>.jpg`, en la carpeta de `--output` |
| Formato | JPEG, 1280×720, menos de 2 MB |
| Escritura | Atómica: si falla, queda la anterior |

Con los mismos argumentos y capas, los dos comandos escriben la misma imagen.

## Entradas

`thumbnail` necesita el MIDI y lo que ya revisa la configuración (fondo y partitura si se nombran). No necesita el audio ni el soundfont; `--audio` se acepta y no cambia la imagen.

## `--json`

`thumbnail` es la ruta del JPG. En `render`, `output` sigue siendo el MP4; en `thumbnail`, `output` y `thumbnail` son el JPG y `duration` es `null`. Los demás comandos no la traen.

```json
{"ok": true, "command": "render", "output": "/ruta/mi-vals.mp4", "thumbnail": "/ruta/mi-vals.jpg", "duration": 66.75,
 "title": "...", "composer": "...", "pianist": "", "warnings": []}
```

Si `render` falla después de escribir el MP4, el video queda y `thumbnail` genera la imagen.
