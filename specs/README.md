# Specs

[← Documentación](../docs/README.md)

Este repo se desarrolla guiado por specs con [Spec Kit](https://github.com/github/spec-kit): primero se acuerda qué debe hacer algo, luego cómo, luego las tareas y al final el código. Las reglas comunes están en la [constitución](../.specify/memory/constitution.md).

| Fase | Spec | Estado |
| --- | --- | --- |
| 1. Generar videos | [001 Línea de comandos](001-cli-de-video/spec.md) | Implementada |
| 1. Generar videos | [002 CLI instalable](002-cli-instalable/spec.md) | Implementada; `--gpu` probado con un cuadro en NVIDIA; Intel sin probar |
| 1. Generar videos | [004 Miniatura automática](004-miniatura/spec.md) | Implementada |
| 1. Generar videos | [006 Manos sin partitura](006-manos-smart/spec.md) | Implementada; falta publicar la versión |
| Futuro | [005 Video con pianista](005-video-con-pianista/spec.md) | Para después; borrador |
| Futuro | [003 Servicio de render](003-servicio-de-render/spec.md) | Aplazado por Edu; nada implementado |
| 2. piano-video-scripts | [001 Drive a YouTube](https://github.com/G00Z-G00Z/piano-video-scripts/blob/main/specs/001-drive-a-youtube/spec.md) | Implementada; probada con una subida privada; [en su propio repo](https://github.com/G00Z-G00Z/piano-video-scripts) |

Cada carpeta tiene `spec.md` (qué y por qué), `plan.md` (cómo), `tasks.md` (en qué orden) y, si expone algo a otros programas, `contracts/`.

## Trabajar con Spec Kit

Las skills están en `.claude/skills/`. En Claude Code:

- `/speckit-specify` describe una función nueva; `/speckit-clarify` pregunta lo ambiguo.
- `/speckit-plan` y `/speckit-tasks` la planean.
- `/speckit-implement` la construye; `/speckit-analyze` y `/speckit-converge` revisan que specs y código coincidan.

Para trabajar en un spec existente, indica su carpeta, por ejemplo `SPECIFY_FEATURE_DIRECTORY=specs/002-cli-instalable`.
