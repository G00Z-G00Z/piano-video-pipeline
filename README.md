# piano-video-pipeline

Grabo una pieza en mi piano digital y este repo arma el video a partir del MIDI: notas que caen sobre un teclado, mi audio grabado (o sintetizado) y texto en español con subtítulos en inglés. También saca la miniatura. Yo solo reviso el guion y el video, y se publica en [mi canal de YouTube](https://www.youtube.com/@EduardoGomez-fr5fd).

Es mi portafolio de piano y, a la vez, un proyecto para demostrar que un canal de YouTube se puede automatizar. Está pensado para que otras personas lo puedan usar con sus propias carpetas, cuentas y configuración.

El repo no dibuja nada por su cuenta: el fondo, el teclado, las notas y los efectos los dibuja [MIDIVisualizer](https://github.com/kosua20/MIDIVisualizer), y el texto lo pone ffmpeg con libass. Este código decide los tiempos, las manos, la configuración y el orden de todo.

## Estado

**Prueba de concepto.** Ya genera el video del Arabesque; falta revisarlo y publicarlo.

| Parte | Estado |
| --- | --- |
| Configuración y validación (`piano-video`) | Funciona |
| Render del video en Docker | Funciona (prueba de concepto) |
| Miniatura automática | Funciona; falta verla con una grabación real |
| CLI instalable (fase 1) | Funciona; falta probarla con GPU |
| Drive y YouTube (fase 2, [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts)) | Subida con confirmación; lo demás especificado |

## Cómo correrlo

Necesitas [Docker](https://docs.docker.com/get-docker/) y [uv](https://docs.astral.sh/uv/getting-started/installation/). No hace falta GPU ni pantalla. La guía completa está en **[Cómo usarlo](docs/uso.md)**.

```bash
uv tool install "git+https://github.com/G00Z-G00Z/piano-video-pipeline#subdirectory=launcher"
piano-video setup                        # una vez
piano-video validate mi-vals --files     # revisa la configuración y los archivos
piano-video preview mi-vals --at 20      # un cuadro: output/mi-vals/preview.png
piano-video render mi-vals               # output/mi-vals/mi-vals.mp4 y .jpg (miniatura)
piano-video thumbnail mi-vals            # solo la miniatura
```

También se puede usar la imagen publicada directamente con `docker run`: ver [Docker](docs/docker.md). Para fijar una versión, instala la etiqueta `@v0.4.0` ([cómo](docs/uso.md#instalar)).

Una pieza es una carpeta con tu MIDI, tu audio y un `piece.toml` corto, en cualquier lugar. Para trabajar en el código se usa [Docker Compose desde el clon](docs/uso.md#desde-el-clon-desarrollo).

## Pruebas

```bash
docker compose run --rm --build test
```

## El plan

1. **Fase 1, este repo:** solo generar videos, con una CLI instalable.
2. **Fase 2, [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts):** bajar las grabaciones de Drive, generar el video y, al aprobarlo, subirlo a YouTube. Después, n8n.

El detalle está en [el plan](docs/plan.md) y en los [specs](specs/README.md).

## Documentación

Empieza en [docs/](docs/README.md):

- [Cómo usarlo](docs/uso.md)
- [Plan y fases](docs/plan.md)
- [Specs (Spec Kit)](specs/README.md)
- [De Drive a YouTube (piano-video-scripts)](https://github.com/G00Z-G00Z/piano-video-scripts)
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
