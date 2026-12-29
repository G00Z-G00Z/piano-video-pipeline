# Docker y nube

[← Documentación](README.md)

La imagen trae Python, ffmpeg, FluidSynth y un soundfont General MIDI libre (`fluid-soundfont-gm`).

```bash
docker compose build
docker compose run --rm pipeline validate pieces/arabesque
```

`compose.yaml` monta `config/` y `pieces/` como solo lectura y `output/` para los resultados, así que puedes cambiar la configuración sin reconstruir la imagen.

## Llevarlo a la nube

El render es un comando sin estado: carpeta de entrada, archivos de salida. Eso sirve en:

- **Un servicio o job de contenedor** (Railway, Cloud Run, ECS): el camino más directo. Falta agregar una API o cola para que n8n lo llame.
- **AWS Lambda con imagen de contenedor:** posible, con [límites](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html) de 15 minutos por ejecución y 10 GB de imagen. Faltaría un handler y medir cuánto tarda un render.
