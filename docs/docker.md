# Docker y nube

[← Documentación](README.md)

La imagen trae Python con las dependencias de `uv.lock`, ffmpeg, FluidSynth, un soundfont General MIDI libre (`fluid-soundfont-gm`), cairo y fuentes para la partitura y los títulos (DejaVu y EB Garamond).

```bash
docker compose build
docker compose run --rm pipeline validate pieces/arabesque
docker compose run --rm pipeline render pieces/arabesque
```

El contenedor corre con tu usuario (`HOST_UID`/`HOST_GID`, 1000 por defecto) para que los archivos de `output/` sean tuyos. Si tu id es otro: `HOST_UID=$(id -u) HOST_GID=$(id -g) docker compose run --rm pipeline render pieces/arabesque`.

`compose.yaml` monta `config/`, `themes/` y `pieces/` como solo lectura y `output/` para los resultados, así que puedes cambiar la configuración, los temas y las imágenes de fondo sin reconstruir la imagen (la imagen también los copia, para usarla sin montajes). El montaje de `./pieces` es obligatorio: las grabaciones (`*.mid`, `*.mp3`, `*.wav`) no van dentro de la imagen, así que sin él el contenedor no encuentra la pieza.

## Llevarlo a la nube

El render es un comando sin estado: carpeta de entrada, archivos de salida. Eso sirve en:

- **Un servicio o job de contenedor** (Railway, Cloud Run, ECS): el camino más directo. Falta agregar una API o cola para que n8n lo llame.
- **AWS Lambda con imagen de contenedor:** posible, con [límites](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html) de 15 minutos por ejecución y 10 GB de imagen. Faltaría un handler y medir cuánto tarda un render.
