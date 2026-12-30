# Tareas: servicio de render

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md). Depende de [T006](../001-cli-de-video/tasks.md). **Aplazadas.**

## Base

- [ ] T001 Mover la composición de adaptadores de `cli.py` a `src/piano_video/bootstrap.py`
- [ ] T002 Mover las revisiones previas (archivos, permisos, fuente) a `application/` para compartirlas
- [ ] T003 Agregar FastAPI, uvicorn y python-multipart en `pyproject.toml`

## Historia 1: pedir un video (P1)

- [ ] T004 [US1] Pruebas del contrato con un render falso en `tests/test_service.py`
- [ ] T005 [US1] `service/bundle.py`: abrir el ZIP rechazando rutas y enlaces que salgan de la carpeta, y claves que lean archivos del servidor (FR-005)
- [ ] T006 [US1] `service/jobs.py`: cola de un trabajo a la vez, estado en `job.json`, recuperación al reiniciar
- [ ] T007 [US1] `service/app.py`: rutas, token, límite de tamaño
- [ ] T008 [US1] Servicio `api` en `compose.yaml` y en los `compose.gpu-*.yaml`
- [ ] T009 [US1] Render real por HTTP en el CI

## Historias 2 y 3

- [ ] T010 [US2] Validar antes de encolar y responder `422`
- [ ] T011 [US3] `preview_at`

## Cierre

- [ ] T012 [P] Borrado por antigüedad
- [ ] T013 [P] `docs/servicio.md` enlazado desde `docs/README.md` y el README
