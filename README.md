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
| Subida a YouTube y descarga desde Drive | Pendiente |
| Automatización con n8n (fase 2) | Pendiente |

## Cómo correrlo

Solo necesitas [Docker](https://docs.docker.com/get-docker/) con Compose. No hace falta GPU ni pantalla. La primera construcción compila MIDIVisualizer y tarda varios minutos.

```bash
git clone https://github.com/G00Z-G00Z/piano-video-pipeline
cd piano-video-pipeline
export HOST_UID=$(id -u) HOST_GID=$(id -g)   # para que los archivos de output/ sean tuyos
docker compose build
docker compose run --rm pipeline validate pieces/arabesque
```

### Sin mi grabación

Mis grabaciones no están en git, así que en un clon nuevo falta `pieces/arabesque/recording.mid` (y el `.mp3`). Tienes dos opciones:

**Con tu propio MIDI** del Arabesque (para otra pieza, sigue [Tu propia pieza](#tu-propia-pieza)):

```bash
cp mi-arabesque.mid pieces/arabesque/recording.mid
docker compose run --rm pipeline render pieces/arabesque --audio synth
```

**Sin ningún MIDI**, genera uno de demostración a partir de la partitura incluida (suena mecánico):

```bash
docker compose run --rm -T --entrypoint python pipeline -c "
import sys, tempfile, partitura
from partitura.score import unfold_part_maximal
part = unfold_part_maximal(partitura.load_musicxml('pieces/arabesque/score.musicxml').parts[0])
with tempfile.NamedTemporaryFile(suffix='.mid') as out:
    partitura.save_score_midi(part, out.name)
    sys.stdout.buffer.write(open(out.name, 'rb').read())
" > pieces/arabesque/recording.mid
docker compose run --rm pipeline render pieces/arabesque --audio synth
```

El video queda en `output/arabesque/arabesque.mp4`. El video de 67 s a 1080p60 tarda unos 6 a 7 minutos en un procesador de 12 hilos.

La portada y el crédito dicen `Piano: <mi nombre>`. Para poner el tuyo, cambia `channel.pianist` en [`config/pipeline.toml`](config/pipeline.toml) (`""` quita el crédito).

### Comandos

```bash
docker compose run --rm pipeline validate pieces/arabesque --files  # exige también la grabación
docker compose run --rm pipeline show pieces/arabesque              # configuración final
docker compose run --rm pipeline preview pieces/arabesque --at 20   # un cuadro: output/arabesque/preview.png
docker compose run --rm pipeline render pieces/arabesque            # el video completo
```

Con la grabación completa puesta (MIDI y `recording.mp3`) se omite `--audio synth`.

### Tu propia pieza

1. Crea `pieces/<pieza>/piece.toml`:

   ```toml
   [piece]
   title = "Título"
   composer = "Compositor"
   midi = "recording.mid"
   score = "score.musicxml"   # opcional: decide qué mano toca cada nota

   [audio]
   source = "file"            # o "synth"
   file = "recording.mp3"
   ```

2. Pon ahí el MIDI, el audio y, si la tienes, la partitura. Sin partitura las manos no se separan (un solo color); con `split = "pitch"` en `[style.hands]` se separan por altura, y con `"off"` nunca ([detalle](docs/configuracion.md#separación-de-manos)).
3. Opcional: crea `pieces/<pieza>/narration.toml` con las tarjetas de texto ([formato](docs/configuracion.md#narración)).
4. Pon tu nombre en `channel.pianist` de [`config/pipeline.toml`](config/pipeline.toml).
5. Revisa, mira un cuadro y genera el video:

   ```bash
   docker compose run --rm pipeline validate pieces/<pieza> --files
   docker compose run --rm pipeline preview pieces/<pieza> --at 20
   docker compose run --rm pipeline render pieces/<pieza>
   ```

El nombre de la carpeta es el nombre de la salida: `pieces/mi-vals` genera `output/mi-vals/mi-vals.mp4`.

El fondo, los colores, el texto y cualquier opción de MIDIVisualizer se cambian en TOML: ver [Configuración](docs/configuracion.md).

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
