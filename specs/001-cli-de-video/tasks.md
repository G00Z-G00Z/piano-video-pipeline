# Tareas: línea de comandos

**Spec**: [spec.md](spec.md). Lo implementado no se lista; solo lo que falta.

## Preparación

- [x] T001 Pasar a `main` la versión con MIDIVisualizer y estos specs (aprobado por Edu el 2026-12-30)

## Frontera "solo videos" (FR-011, FR-012)

- [ ] T002 Quitar `[publish]` y `[text]` de `config/pipeline.toml`, `src/piano_video/domain/settings.py` y sus pruebas
- [ ] T003 [P] Quitar `DRIVE_INPUT_FOLDER_ID` y `REVIEW_EMAIL` de `.env.example`
- [ ] T004 [P] Actualizar `docs/pipeline.md`, `docs/configuracion.md`, `docs/docker.md` y el README
- [x] T005 Cerrar el PR #1 sin mezclarlo: su código está en piano-video-scripts

## Resultado para otros programas (FR-010)

- [ ] T006 [US1] Que el caso de uso devuelva un resultado (ruta, duración, datos de la pieza, avisos) en `src/piano_video/application/render.py`
- [ ] T007 [US1] Agregar `render --json` en `src/piano_video/cli.py`, con su prueba en `tests/test_cli.py`

## Datos personales

- [ ] T008 Dejar `channel.pianist` vacío en `config/pipeline.toml`; el nombre de Edu va en la configuración de piano-video-scripts
