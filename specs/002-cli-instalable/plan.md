# Plan: CLI instalable

**Spec**: [spec.md](spec.md) | **Contrato**: [contracts/cli.md](contracts/cli.md) | **Fecha**: 2026-12-30

## Contexto técnico

- **Dentro de la imagen**: el `piano-video` actual, con las capas, argumentos y salida del contrato.
- **En el equipo**: `launcher/`, un proyecto Python aparte, sin dependencias, con el mismo comando. Se instala con `uv tool install "git+https://github.com/G00Z-G00Z/piano-video-pipeline#subdirectory=launcher"`.
- **Imagen**: `piano-video-pipeline:<versión>` (y `-gpu`). `setup` la descarga de Docker Hub (`g00zg00z/piano-video`) y le pone ese nombre; con `--source` la construye con `docker build`.

## Diseño del comando del equipo

- Montajes con la **misma ruta** dentro y fuera, así no hay que traducir rutas. Los argumentos que son rutas se vuelven absolutas.
- Corre como tu usuario, con la carpeta actual como carpeta de trabajo.
- `--gpu` detecta la versión del driver NVIDIA o la tarjeta y grupos Intel; equivale a los `compose.gpu-*.yaml`.
- Reenvía las señales y devuelve el código de salida del contenedor.

## Versiones y publicación

- La versión se escribe en `pyproject.toml` (imagen) y en `launcher/src/piano_video_launcher/__init__.py` (comando; `hatchling` la lee de ahí porque `uv_build` no lee versiones del código). Una prueba y el workflow comprueban que coincidan.
- `publish.yml` publica solo desde la etiqueta `v<versión>`, al subirla o al correrlo a mano sobre ella.
- Pasos y uso de la imagen: [Docker](../../docs/docker.md).

## Revisión de la constitución

II: el lanzador no reimplementa nada, solo monta y llama. IV: solo Docker. V: sin credenciales.
