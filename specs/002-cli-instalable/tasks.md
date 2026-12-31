# Tareas: CLI instalable

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md). Incluye [T002 a T008](../001-cli-de-video/tasks.md).

## Dentro de la imagen

- [x] T001 [US2] Capas fábrica, `--config`, `piece.toml`, argumentos y `--set`
- [x] T002 [US2] Argumentos con nombre del contrato y `piece.toml` opcional
- [x] T003 [US3] `--json`, códigos de salida, errores sin traceback y `--verbose`
- [x] T004 [US1] `--version`, nombre y versión de la imagen

## En el equipo

- [x] T005 [US1] `launcher/` con `setup` y los montajes, con pruebas
- [x] T006 [US1] `--gpu nvidia|intel`
- [x] T007 [US1] CI: instalar con `uv` y generar un video con carpetas fuera del repo
- [x] T008 [US1] Documentar en `docs/uso.md` y el README

## Imagen publicada

- [x] T009 [US4] Licencias y etiquetas OCI en la imagen
- [x] T010 [US4] Workflow de publicación y prueba de la imagen con `docker run` en el CI
- [x] T011 [US4] Documentar el uso con `docker run`
- [ ] T012 [US4] Primera publicación (faltan los secretos de Docker Hub en el repo, Edu)
- [ ] T013 [US1] Que `setup` descargue la imagen publicada en lugar de construirla

## Sin verificar

El CI cubre la imagen completa y el render con el comando instalado. `--gpu` solo tiene pruebas de los argumentos de Docker: falta probarlo en un equipo con GPU NVIDIA e Intel.
