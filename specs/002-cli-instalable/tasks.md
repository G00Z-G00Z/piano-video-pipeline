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
- [x] T012 [US4] Primera publicación
- [x] T013 [US1] Que `setup` descargue la imagen publicada en lugar de construirla

## Versiones y documentación

- [x] T014 [US5] Versión 0.3.0 en dos archivos, con prueba de que coinciden (FR-013)
- [x] T015 [US5] `publish.yml` publica solo desde la etiqueta de la versión (FR-014)
- [x] T016 [US4] Documentar la imagen, GPU, construcción y publicación en `docs/docker.md`

## Pendiente (convergencia)

- [x] T017 Publicar la versión 0.3.0 subiendo la etiqueta `v0.3.0` per FR-013 (partial)
- [ ] T018 Probar `--gpu nvidia` e `--gpu intel` en hardware, también con la imagen publicada `-gpu`, per FR-007 (partial)

## Sin verificar

El CI cubre la imagen completa y el render con el comando instalado. `--gpu` se probó en un equipo con NVIDIA sacando un cuadro; falta un render completo con la CLI y probarlo con Intel.
