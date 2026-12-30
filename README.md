# piano-video-pipeline

Grabo una pieza en mi piano digital y este repo arma el video a partir del MIDI: notas que caen sobre un teclado, mi audio grabado (o sintetizado) y texto en español con subtítulos en inglés. Yo solo reviso el guion y el video, y se publica en [mi canal de YouTube](https://www.youtube.com/@EduardoGomez-fr5fd).

Es mi portafolio de piano y, a la vez, un proyecto para demostrar que un canal de YouTube se puede automatizar. Está pensado para que otras personas lo puedan usar con sus propias carpetas, cuentas y configuración.

El repo no dibuja nada por su cuenta: el fondo, el teclado, las notas y los efectos los dibuja [MIDIVisualizer](https://github.com/kosua20/MIDIVisualizer), y el texto lo pone ffmpeg con libass. Este código decide los tiempos, las manos, la configuración y el orden de todo.

## Estado

**Prueba de concepto.** Ya genera el video del Arabesque; falta revisarlo y publicarlo.

| Parte | Estado |
| --- | --- |
| Configuración y validación (`piano-video`) | Funciona |
| Render del video en Docker | Funciona (prueba de concepto) |
| [Subida a YouTube](docs/youtube.md) | Implementada; falta la primera subida real |
| Descarga desde Drive | Pendiente |
| Automatización con n8n (fase 2) | Pendiente |

## Cómo correrlo

Solo necesitas [Docker](https://docs.docker.com/get-docker/) con Compose. No hace falta GPU ni pantalla. La guía completa, desde el clon hasta tu video, está en **[Cómo usarlo](docs/uso.md)**.

```bash
git clone https://github.com/G00Z-G00Z/piano-video-pipeline
cd piano-video-pipeline
cp .env.example .env
printf 'HOST_UID=%s\nHOST_GID=%s\n' "$(id -u)" "$(id -g)" >> .env   # para que los videos sean tuyos
docker compose build
docker compose run --rm pipeline validate pieces/<pieza> --files   # revisa la configuración y los archivos
docker compose run --rm pipeline preview pieces/<pieza> --at 20    # un cuadro: output/<pieza>/preview.png
docker compose run --rm pipeline render pieces/<pieza>             # output/<pieza>/<pieza>.mp4
```

Una pieza es una carpeta con tu MIDI, tu audio y un `piece.toml` corto ([agregar tu canción](docs/uso.md#agregar-tu-canción)). Las canciones pueden vivir [fuera del repo](docs/uso.md#canciones-en-otra-carpeta) con `PIECES_DIR` en `.env`.

Cuando el video te guste, [súbelo a tu canal](docs/youtube.md) (queda privado; antes hay que crear las credenciales de Google):

```bash
docker compose run --rm --service-ports youtube auth               # una vez
docker compose run --rm youtube upload pieces/<pieza>
```

## Pruebas

```bash
docker compose run --rm --build test
```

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

El detalle está en [el plan](docs/plan.md).

## Documentación

Empieza en [docs/](docs/README.md):

- [Cómo usarlo](docs/uso.md)
- [Plan y fases](docs/plan.md)
- [Cómo funciona el pipeline](docs/pipeline.md)
- [Arquitectura del código](docs/arquitectura/README.md)
- [Configuración](docs/configuracion.md)
- [Docker y nube](docs/docker.md)
- [Guion del Arabesque (borrador)](docs/guion-arabesque.md)
- [Mi setup](docs/setup.md)
- [Integración con n8n y Google Drive](docs/n8n-drive.md)
- [Investigación de herramientas](docs/investigacion.md)

## Licencia

El código se publica bajo la [licencia MIT](LICENSE). Las partituras, grabaciones, imágenes y soundfonts pueden tener sus propias licencias: la [partitura del Arabesque](pieces/arabesque/SOURCE.md) es de dominio público y el [fondo](assets/backgrounds/SOURCE.md) es CC0. MIDIVisualizer se descarga y compila al construir la imagen y tiene su propia [licencia MIT](https://github.com/kosua20/MIDIVisualizer/blob/master/LICENSE).
