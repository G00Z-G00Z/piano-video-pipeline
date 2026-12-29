# piano-video-pipeline

Grabo una pieza en mi piano digital y este repo arma el video a partir del MIDI: notas cayendo (o partitura), mi audio grabado o sintetizado y texto en español con subtítulos en inglés. Yo solo reviso el guion y el video, y se publica en [mi canal de YouTube](https://www.youtube.com/@EduardoGomez-fr5fd).

Es mi portafolio de piano y, a la vez, un proyecto para demostrar que un canal de YouTube se puede automatizar. Está pensado para que otras personas lo puedan usar con sus propias carpetas, cuentas y configuración.

## Estado

**Prueba de concepto.** Ya genera el video del Arabesque; falta revisarlo y publicarlo.

| Parte | Estado |
| --- | --- |
| Plan y documentación | Escritos |
| Configuración y validación (`piano-video`) | Funciona |
| Imagen de Docker con las herramientas de audio y video | Lista |
| Render del video (notas cayendo o partitura sincronizada) | Prueba de concepto |
| Subida a YouTube y descarga desde Drive | Pendiente |
| Automatización con n8n (fase 2) | Pendiente |

## El plan

Primero todo corre desde el repo; cuando funcione, n8n automatiza el mismo render.

```mermaid
flowchart TD
    subgraph F1[Fase 1: desde el repo]
        A[MIDI en carpeta local o descargado de Drive] --> B[Guion ES + EN]
        B --> C{Reviso guion}
        C -->|cambios| B
        C -->|ok| D[Render en Docker]
        D --> E{Reviso video}
        E -->|cambios| D
        E -->|ok| G[Subida a YouTube]
    end
    subgraph F2[Fase 2: automatización]
        H[Grabación en Drive] --> I[n8n: detecta, pide revisiones por correo y llama al mismo render]
    end
    F1 -.->|cuando ya funcione| F2
```

La primera prueba es un video del Arabesque de Burgmüller hecho por script. El detalle está en [el plan](docs/plan.md).

## Uso

Con Docker:

```bash
docker compose run --rm pipeline validate pieces/arabesque
docker compose run --rm pipeline preview pieces/arabesque --at 20   # un cuadro en PNG
docker compose run --rm pipeline render pieces/arabesque   # output/arabesque/arabesque.mp4
```

Sin Docker, con [uv](https://docs.astral.sh/uv/):

```bash
uv run piano-video validate pieces/arabesque
```

## Documentación

Empieza en [docs/](docs/README.md):

- [Plan y fases](docs/plan.md)
- [Cómo funciona el pipeline](docs/pipeline.md)
- [Arquitectura: cómo está hoy el código](docs/arquitectura/README.md)
- [Mi setup](docs/setup.md)
- [Integración con n8n y Google Drive](docs/n8n-drive.md)
- [Configuración](docs/configuracion.md)
- [Guion del Arabesque (borrador)](docs/guion-arabesque.md)
- [Docker y nube](docs/docker.md)
- [Investigación de herramientas](docs/investigacion.md)

## Licencia

El código se publica bajo la [licencia MIT](LICENSE). Las partituras, grabaciones y soundfonts pueden tener sus propias licencias.
