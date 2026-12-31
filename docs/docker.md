# Docker y nube

[← Documentación](README.md)

La forma normal de usar Docker aquí es el [comando instalado](uso.md#instalar), que descarga la imagen y arma el `docker run` por ti. Este documento explica la imagen: usarla sin el comando, construirla, publicarla y llevarla a la nube.

## La imagen publicada

Está en Docker Hub: [`g00zg00z/piano-video`](https://hub.docker.com/r/g00zg00z/piano-video). Solo para `linux/amd64`.

| Etiqueta | Contenido |
| --- | --- |
| `X.Y.Z` | La versión `X.Y.Z`, dibujo por software |
| `X.Y.Z-gpu` | Lo mismo más VirtualGL, para dibujar con GPU |
| `latest`, `latest-gpu` | La última publicación |

`X.Y.Z` es la misma versión que la del comando (`piano-video --version`) y la de la etiqueta de git `vX.Y.Z` (desde la 0.3.0; las anteriores no tienen etiqueta de git). Para repetir un resultado, fija la versión en lugar de usar `latest`.

### Cómo se relaciona con `piano-video setup`

`piano-video setup` descarga `g00zg00z/piano-video:<su versión>` (con `--gpu`, `<su versión>-gpu`) y le pone el nombre local `piano-video-pipeline:<versión>` (o `piano-video-pipeline-gpu:<versión>`). Cada `render` corre esa imagen local con `--pull never`. Con `--source` no descarga nada: la construye.

## Usarla con `docker run`

Sin `uv`, la imagen es la misma CLI: recibe los [mismos subcomandos y argumentos](uso.md#ejemplos).

```bash
alias piano-video='docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:$PWD" -w "$PWD" g00zg00z/piano-video:0.4.0'
piano-video render mi-vals
```

| Opción | Para qué |
| --- | --- |
| `--rm` | Borrar el contenedor (y los cuadros temporales) al terminar |
| `--user "$(id -u):$(id -g)"` | Que los videos sean tuyos. Sin ella corre como el usuario `app` de la imagen, que puede no tener permiso de escribir en tu carpeta |
| `-v "$PWD:$PWD"` | Montar la carpeta actual en la misma ruta, así las rutas valen dentro y fuera |
| `-w "$PWD"` | Que las rutas relativas y `./output/` partan de tu carpeta |

El contenedor solo ve lo que montas: deja ahí la pieza y todo lo que nombres, o agrega otro `-v /ruta:/ruta:ro`. La salida tiene que quedar en una carpeta montada con escritura. No montes nada sobre carpetas de la imagen (`/app`, `/usr`, `/etc`, `/tmp`…). Con esta forma no existen `setup` ni `--mount`.

### Con GPU

Usa la etiqueta `-gpu` y agrega las opciones de tu GPU; son las que usa el comando instalado y las de [`compose.gpu-nvidia.yaml`](../compose.gpu-nvidia.yaml) y [`compose.gpu-intel.yaml`](../compose.gpu-intel.yaml). Aquí `--gpu` no basta: lo que activa la GPU son estas opciones de Docker.

> La GPU **no se ha probado con la imagen publicada**. Las [mediciones](uso.md#recursos-que-consume) son de un render en una sola máquina.

NVIDIA (requiere el [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)):

```bash
driver=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -n1)
lib=/usr/lib/x86_64-linux-gnu/libnvidia-gpucomp.so.$driver
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:$PWD" -w "$PWD" \
  --gpus all -e PIANO_VIDEO_VGL_DEVICE=egl -e NVIDIA_DRIVER_CAPABILITIES=all \
  --mount "type=bind,source=$lib,target=$lib,readonly" \
  g00zg00z/piano-video:0.4.0-gpu render mi-vals
```

El `--mount` de `libnvidia-gpucomp.so` es porque algunas versiones del toolkit no montan esa librería.

Intel (la tarjeta se ve con `ls -l /dev/dri/by-path`):

```bash
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:$PWD" -w "$PWD" \
  --device /dev/dri:/dev/dri \
  --group-add "$(getent group video | cut -d: -f3)" \
  --group-add "$(getent group render | cut -d: -f3)" \
  -e PIANO_VIDEO_VGL_DEVICE=/dev/dri/card1 \
  g00zg00z/piano-video:0.4.0-gpu render mi-vals
```

## La imagen por dentro

El [`Dockerfile`](../Dockerfile) tiene varias etapas:

1. `midivisualizer`: compila MIDIVisualizer 7.3 en el commit `1c942137679bc1846fd278d1e57ff91c71e94b72` (solo exportación PNG), más un parche propio ([`docker/midivisualizer-raw-output.patch`](../docker/midivisualizer-raw-output.patch)) que puede enviar los cuadros crudos por una tubería.
2. `runtime`: Python con las dependencias de `uv.lock`, ese binario, ffmpeg con libass, FluidSynth y un soundfont libre (`fluid-soundfont-gm`), las fuentes EB Garamond y DejaVu, y Xvfb con Mesa para dibujar sin GPU ni pantalla.
3. `gpu` (opcional): `runtime` más VirtualGL 3.1.5 (descarga con checksum) y las librerías EGL.
4. `test`: `runtime` más pytest.

Los valores de fábrica están en `/app/config/pipeline.toml` (variable `PIANO_VIDEO_DEFAULTS`), así que no dependen de la carpeta de trabajo. El contenedor arranca con `tini`: sin él, el servidor X virtual (`xvfb-run`) se queda colgado cuando es el proceso 1.

## Construirla localmente

Para el comando instalado:

```bash
piano-video setup --source .                                        # desde un clon
piano-video setup --source https://github.com/G00Z-G00Z/piano-video-pipeline.git#v0.4.0
```

A mano (`--target runtime` o `gpu`):

```bash
docker build --target runtime -t piano-video-pipeline:local .
```

Con Docker Compose, para desarrollar ([detalle](uso.md#desde-el-clon-desarrollo)):

```bash
docker compose build
docker compose run --rm pipeline render pieces/arabesque
docker compose run --rm --build test
```

`compose.yaml` monta `assets/`, `config/` y `pieces/` como solo lectura y `output/` para los resultados, así que puedes cambiar la configuración y los fondos sin reconstruir. El montaje de la carpeta de piezas es obligatorio: las grabaciones no van dentro de la imagen. El contenedor corre con `HOST_UID`/`HOST_GID` (1000 por defecto):

```bash
HOST_UID=$(id -u) HOST_GID=$(id -g) docker compose run --rm pipeline render pieces/arabesque
```

## Publicar una versión

El workflow [`publish.yml`](../.github/workflows/publish.yml) construye `runtime` y `gpu`, genera un video de prueba con su miniatura con `runtime` y publica `X.Y.Z`, `X.Y.Z-gpu`, `latest` y `latest-gpu`. Solo publica desde una etiqueta `vX.Y.Z` que coincida con la versión del código.

La versión está en dos archivos: [`pyproject.toml`](../pyproject.toml) (la imagen) y [`launcher/src/piano_video_launcher/__init__.py`](../launcher/src/piano_video_launcher/__init__.py) (el comando). Una prueba y el workflow fallan si difieren. Para publicar:

1. Cambia la versión: `uv version X.Y.Z` (actualiza `pyproject.toml` y `uv.lock`) y edita `__version__` en el `__init__.py` del lanzador. Actualiza también la versión de los ejemplos de la documentación.
2. `uv run pytest`, haz commit y súbelo a `main`; espera a que el CI pase.
3. `git tag vX.Y.Z && git push origin vX.Y.Z`. El push de la etiqueta publica la imagen.

Para repetir una publicación que falló: *Actions → Publish Docker image → Run workflow* y en *Use workflow from* elige la etiqueta (desde una rama el workflow falla). No muevas una etiqueta ya publicada: saca una versión nueva. Publicar una etiqueta vieja devuelve `latest` a esa versión.

Secretos necesarios en el repo de GitHub (*Settings → Secrets and variables → Actions*): `DOCKERHUB_USERNAME` y `DOCKERHUB_TOKEN` (un [token de acceso](https://docs.docker.com/security/for-developers/access-tokens/) con permiso de lectura y escritura).

## Recursos

MIDIVisualizer dibuja mientras ffmpeg codifica y los cuadros pasan por una tubería, así que un render casi no usa disco temporal (con `render.frames = "png"` sí: el log dice cuánto). El dibujo usa la CPU, salvo que actives la GPU. El CI no usa GPU.

Con GPU, el adaptador ejecuta MIDIVisualizer con `vglrun -d <dispositivo>` (variable `PIANO_VIDEO_VGL_DEVICE`), quita `LIBGL_ALWAYS_SOFTWARE` y `GALLIUM_DRIVER`, y antes comprueba con `glxinfo` que el renderizador no sea por software.

## Llevarlo a la nube

El render es un comando sin estado: carpeta de entrada, archivos de salida. Eso sirve en un servicio o job de contenedor (Railway, Cloud Run, ECS); para llamarlo desde otra máquina falta el [servicio HTTP](../specs/003-servicio-de-render/spec.md), que está aplazado. AWS Lambda con imagen de contenedor tiene [límites](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html) de 15 minutos, 10 GB de imagen y disco temporal que habría que comprobar contra lo que usa un render.
