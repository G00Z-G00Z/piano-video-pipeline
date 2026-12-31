# Tareas: CLI instalable

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md). Incluye [T002 a T008](../001-cli-de-video/tasks.md).

## Dentro de la imagen

- [ ] T001 [US2] Capas fábrica, `--config`, `piece.toml`, argumentos y `--set`
- [ ] T002 [US2] Argumentos con nombre del contrato y `piece.toml` opcional
- [ ] T003 [US3] `--json`, códigos de salida, errores sin traceback y `--verbose`
- [ ] T004 [US1] `--version`, nombre y versión de la imagen

## En el equipo

- [ ] T005 [US1] `launcher/` con `setup` y los montajes, con pruebas
- [ ] T006 [US1] `--gpu nvidia|intel`
- [ ] T007 [US1] CI: instalar con `uv` y generar un video con carpetas fuera del repo
- [ ] T008 [US1] Documentar en `docs/uso.md` y el README
