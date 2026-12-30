# piano-youtube-etl

Baja mis grabaciones de Google Drive, genera el video con [piano-video-pipeline](https://github.com/G00Z-G00Z/piano-video-pipeline) y, cuando lo apruebo, lo sube a YouTube. Guarda configuraciones y guiones; nunca videos ni credenciales.

## Estado

| Parte | Estado |
| --- | --- |
| Autorizar el canal y subir un video ya generado | Código y pruebas; sin probar contra una cuenta real |
| Drive, render, aprobación y `run` | Solo especificado |

## Uso

Solo necesitas Docker.

```bash
cp .env.example .env
docker compose build
docker compose run --rm --service-ports etl auth                  # una vez, ver docs/youtube.md
docker compose run --rm etl publish pieces/example --video output/example/example.mp4 --dry-run
docker compose run --rm --build test
```

## Documentación

- [Subir a YouTube](docs/youtube.md)
- [Constitución](.specify/memory/constitution.md)
- [Spec](specs/001-drive-a-youtube/spec.md), [plan](specs/001-drive-a-youtube/plan.md) y [tareas](specs/001-drive-a-youtube/tasks.md)
- [Configuración de publicación](specs/001-drive-a-youtube/contracts/publish-toml.md)

## Licencia

[MIT](LICENSE).
