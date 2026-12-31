# Docker y nube

[← Documentación](README.md)

El [`Dockerfile`](../Dockerfile) tiene varias etapas:

1. `midivisualizer`: compila MIDIVisualizer 7.3 en el commit `1c942137679bc1846fd278d1e57ff91c71e94b72` (solo exportación PNG).
2. `runtime`: Python con las dependencias de `uv.lock`, ese binario, ffmpeg con libass, FluidSynth y un soundfont libre (`fluid-soundfont-gm`), las fuentes EB Garamond y DejaVu, y Xvfb con Mesa para dibujar sin GPU ni pantalla.
3. `gpu` (opcional): `runtime` más VirtualGL 3.1.5 (descarga con checksum) y las librerías EGL. Solo se construye con [`compose.gpu-nvidia.yaml` o `compose.gpu-intel.yaml`](uso.md#dibujar-con-gpu-opcional).
4. `test`: `runtime` más pytest.

La imagen se usa de dos maneras:

- **Comando instalado** ([`launcher/`](../launcher/)): `piano-video setup` la descarga de Docker Hub (o la construye con `--source`) como `piano-video-pipeline:<versión>` (o `-gpu`) y cada llamada hace un `docker run` con tu usuario, tus carpetas montadas en la misma ruta y la carpeta actual como carpeta de trabajo.
- **Docker Compose**, para desarrollar:

```bash
docker compose build
docker compose run --rm pipeline render pieces/arabesque
docker compose run --rm --build test
```

Los valores de fábrica están en `/app/config/pipeline.toml` (variable `PIANO_VIDEO_DEFAULTS`), así que no dependen de la carpeta de trabajo.

Con Compose, el contenedor corre con tu usuario (`HOST_UID`/`HOST_GID`, 1000 por defecto) para que los archivos de `output/` sean tuyos:

```bash
HOST_UID=$(id -u) HOST_GID=$(id -g) docker compose run --rm pipeline render pieces/arabesque
```

`compose.yaml` monta `assets/`, `config/` y `pieces/` como solo lectura y `output/` para los resultados (las dos últimas se cambian con `PIECES_DIR` y `OUTPUT_DIR`, ver [Cómo usarlo](uso.md#desde-el-clon-desarrollo)), así que puedes cambiar la configuración y los fondos sin reconstruir. El montaje de la carpeta de piezas es obligatorio: las grabaciones no van dentro de la imagen.

El contenedor arranca con `tini`: sin él, el servidor X virtual (`xvfb-run`) se queda colgado cuando es el proceso 1.

## Recursos

MIDIVisualizer escribe cada cuadro como PNG dentro del contenedor antes de que ffmpeg arme el video, así que un render necesita espacio temporal en el disco de Docker. El log dice cuánto usó (ver las [cifras del Arabesque](pipeline.md#resultado-con-el-arabesque)). El dibujo usa la CPU, salvo que actives la [GPU](uso.md#dibujar-con-gpu-opcional). El CI no usa GPU.

Con GPU, el adaptador ejecuta MIDIVisualizer con `vglrun -d <dispositivo>` (variable `PIANO_VIDEO_VGL_DEVICE`, que definen `--gpu` y los archivos `compose.gpu-*.yaml`), quita `LIBGL_ALWAYS_SOFTWARE` y `GALLIUM_DRIVER`, y antes comprueba con `glxinfo` que el renderizador no sea por software.

## Llevarlo a la nube

El render es un comando sin estado: carpeta de entrada, archivos de salida. Eso sirve en un servicio o job de contenedor (Railway, Cloud Run, ECS); para llamarlo desde otra máquina falta el [servicio HTTP](../specs/003-servicio-de-render/spec.md), que está aplazado. AWS Lambda con imagen de contenedor tiene [límites](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html) de 15 minutos, 10 GB de imagen y disco temporal que habría que comprobar contra lo que usa un render.
