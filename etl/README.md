# ETL: de Drive a YouTube (fase 2)

[← README](../README.md)

Todavía no hay código. Esta carpeta guarda los specs del segundo repo hasta que exista, y está pensada para copiarse completa.

El ETL baja las grabaciones de Google Drive, genera el video con la [CLI de este repo](../specs/002-cli-instalable/spec.md) y, cuando lo apruebas, lo sube a YouTube. El segundo repo será público: guarda configuraciones y guiones, nunca videos.

| Documento | Contenido |
| --- | --- |
| [Constitución](constitution.md) | Reglas del repo |
| [Spec](specs/001-drive-a-youtube/spec.md) | Qué hace |
| [Plan](specs/001-drive-a-youtube/plan.md) | Cómo |
| [Tareas](specs/001-drive-a-youtube/tasks.md) | En qué orden |
| [Configuración de publicación](specs/001-drive-a-youtube/contracts/publish-toml.md) | El `publish.toml` de cada pieza |

## Cómo moverlo a su repo

1. Crear el repo y correr ahí `specify init --here --integration claude`.
2. Copiar `constitution.md` a `.specify/memory/constitution.md` y `specs/` a la raíz.
3. Cambiar los enlaces a `../specs/` por la URL de este repo.
4. Traer el código de subida del [PR #1](https://github.com/G00Z-G00Z/piano-video-pipeline/pull/1) (ver [plan](specs/001-drive-a-youtube/plan.md#código-que-ya-existe)) y borrar esta carpeta de aquí.
