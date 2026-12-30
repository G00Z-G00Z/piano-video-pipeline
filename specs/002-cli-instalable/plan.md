# Plan: CLI instalable

**Spec**: [spec.md](spec.md) | **Fecha**: 2026-12-30

## Contexto técnico

- La imagen actual ya contiene el comando `piano-video` y sus dependencias. Falta darle nombre y versión.
- El comando de la computadora es un lanzador pequeño en Python, sin dependencias, que se instala con `uv tool install` desde una subcarpeta del repo. Traduce las rutas a montajes y llama a `docker run` con tu usuario.

## Cambios

```text
compose.yaml    # image: piano-video-pipeline
launcher/       # proyecto aparte y mínimo: el comando del equipo
src/piano_video/cli.py   # --version
```

Uso desde otro proyecto (piano-video-scripts):

```dockerfile
FROM piano-video-pipeline
```

## Riesgos

- El lanzador tiene que montar también las carpetas a las que apuntan la configuración y `--audio`.
- Instalar el lanzador en la computadora de Edu se le pregunta antes.
