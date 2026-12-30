# Plan: servicio de render

**Spec**: [spec.md](spec.md) | **Contrato**: [contracts/api.md](contracts/api.md) | **Fecha**: 2026-12-30

## Contexto técnico

- **Lenguaje**: el mismo paquete Python.
- **Dependencias nuevas**: FastAPI, uvicorn y python-multipart (librerías en vez de un servidor propio).
- **Cola**: un hilo de trabajo dentro del proceso y una carpeta por trabajo con su `job.json`. Sin Redis ni base de datos: hay un usuario y un render a la vez.
- **Recursos**: un render usa hasta 1.8 GB de RAM, unos 600 MB de disco temporal y casi todos los núcleos.

## Revisión de la constitución

- I: no conoce Drive ni YouTube. II: comparte el caso de uso. IV: misma imagen. V: el token solo va en `.env`.

## Cambios

```text
src/piano_video/
  bootstrap.py          # arma los adaptadores (hoy dentro de cli.py)
  application/render.py # revisiones previas compartidas y resultado
  service/
    app.py              # rutas y autenticación
    jobs.py             # cola y estado en disco
    bundle.py           # abrir el ZIP de forma segura
compose.yaml            # servicio `api`, publicado solo en 127.0.0.1
```

Variables: `PIANO_VIDEO_API_TOKEN` (obligatoria), `API_PORT` (8080), `MAX_UPLOAD_MB` (500), `JOB_RETENTION_HOURS` (72), `JOBS_DIR`.

## Riesgos

- Sin GPU en la nube, el render puede tardar bastante más que lo medido (5 min 49 s en 12 hilos). No está medido.
- Abrir el servicio a internet requiere además HTTPS (lo da la plataforma); en local queda solo en `127.0.0.1`.
