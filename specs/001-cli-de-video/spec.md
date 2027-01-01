# Especificación: generar videos desde la línea de comandos

**Carpeta**: `specs/001-cli-de-video` | **Creada**: 2026-12-30 | **Estado**: implementada

**Origen**: documentación y código existentes (`docs/`, `src/piano_video/`).

Describe la generación de video de `piano-video`. La línea de comandos vigente (capas, argumentos, `--json` y códigos de salida) la define [002](../002-cli-instalable/spec.md). El detalle de cada clave está en [Configuración](../../docs/configuracion.md) y el de la entrada en [la carpeta de una pieza](contracts/carpeta-de-pieza.md).

## Escenarios de usuario

### Historia 1: generar el video de una pieza (P1)

Grabo una pieza, pongo el MIDI (y el audio) en una carpeta con un `piece.toml` corto y obtengo el MP4.

**Prueba independiente**: con una carpeta que solo tenga `piece.toml` y un MIDI, `render` produce un MP4 reproducible con audio sintetizado.

1. **Dado** una pieza válida, **cuando** corro `render`, **entonces** sale `output/<pieza>/<pieza>.mp4` con fondo, teclado, notas que caen, portada y crédito.
2. **Dado** `audio.source = "file"`, **cuando** corro `render`, **entonces** el audio grabado queda alineado con las notas y el log dice el desfase y la confianza.
3. **Dado** un audio que no es la misma toma que el MIDI, **cuando** corro `render`, **entonces** falla con un error y no deja un video a medias.

### Historia 2: revisar antes de gastar minutos (P2)

Quiero saber si algo está mal y ver cómo se verá antes del render completo.

1. **Dado** un error en el TOML o en la narración, **cuando** corro `validate`, **entonces** dice qué clave o tarjeta y por qué.
2. **Dado** `validate --files` sin la grabación, **entonces** falla y nombra los archivos que faltan.
3. **Dado** `preview --at N`, **entonces** guarda un PNG con lo que se vería en ese segundo del video.
4. **Dado** `show`, **entonces** imprime la configuración final en JSON.

### Historia 3: hacerlo mío (P3)

Otra persona cambia su nombre, colores, fondo y carpetas sin tocar código.

1. **Dado** `PIECES_DIR` y `OUTPUT_DIR` en `.env`, **cuando** corro `render`, **entonces** lee y escribe en esas carpetas.
2. **Dado** una clave en `piece.toml`, **entonces** gana sobre `config/pipeline.toml` solo para esa pieza.
3. **Dado** un archivo de GPU en `COMPOSE_FILE`, **entonces** dibuja con la GPU, o falla si terminara dibujando por software.

### Casos límite

- MIDI sin notas: error.
- Notas fuera de `min-key`/`max-key`: aviso, se genera.
- Partitura que no empareja: aviso; según `style.hands.split`, separa por altura, estima las manos o usa un color.
- Sin espacio para el crédito fuera de las teclas: aviso y se omite.
- Carpeta de salida no montada o sin permiso: error antes de dibujar.
- Render interrumpido o ffmpeg fallido: el MP4 anterior queda intacto.

## Requisitos funcionales

### Implementados

- **FR-001**: DEBE ofrecer `validate`, `show`, `preview` y `render` sobre la carpeta de una pieza.
- **FR-002**: DEBE combinar las [capas de 002](../002-cli-instalable/contracts/cli.md#capas-de-configuración) y rechazar secciones o claves desconocidas.
- **FR-003**: DEBE usar audio sintetizado (`synth`) o grabado (`file`), y en el segundo caso estimar desfase y escala salvo que se den a mano.
- **FR-004**: DEBE separar las manos según `style.hands.split` (`auto`, `pitch`, `smart`, `off`), usando la partitura MusicXML cuando existe. `smart` y las correcciones por tramos: [spec 006](../006-manos-smart/spec.md).
- **FR-004b**: DEBE aplicar las correcciones `[[style.hands.section]]` (`start` y `end` en segundos de la pieza, `split` en nota MIDI) sobre cualquier modo salvo `off`, y rechazar claves desconocidas, tipos erróneos y traslapes.
- **FR-005**: DEBE mostrar portada, crédito y tarjetas de `narration.toml` (español e inglés) sin tapar las teclas que toca la pieza.
- **FR-006**: DEBE aceptar fondo, colores, tipografía y cualquier opción de MIDIVisualizer que no rompa la sincronía.
- **FR-007**: DEBE entregar H.264 (BT.709) y AAC al tamaño y cuadros por segundo configurados, con ganancia constante (pico real en −1 dBTP).
- **FR-008**: DEBE terminar con código 0 si todo salió bien y distinto de 0 si no, con errores en stderr.
- **FR-009**: DEBE funcionar solo con Docker, sin GPU ni pantalla; la GPU es opcional.
- **FR-013**: `render` DEBE pasar los cuadros de MIDIVisualizer a ffmpeg crudos y por una tubería (`render.frames = "pipe"`), sin PNG temporales, con la misma imagen que por PNG. `render.frames = "png"` conserva el camino anterior. Si el dibujo falla a medias, el MP4 anterior queda intacto.
- **FR-014**: `render.preset` DEBE elegir el preset de x264; el de fábrica es `medium`.
- **FR-015** (en `main`, aún sin publicar; posterior a la 0.5.0): `render.encoder` DEBE elegir entre `x264` (de fábrica) y `nvenc`, con `render.nvenc_cq` para la calidad de NVENC. Si se pide `nvenc` y no está disponible, `render` DEBE fallar antes de dibujar con un mensaje que lo diga.

### Frontera "solo videos"

- **FR-010**: `render` DEBE poder imprimir su resultado en JSON (ruta, duración, título, compositor, pianista, avisos) para que otro programa lo use.
- **FR-011**: El pipeline NO DEBE tener ajustes de publicación: se quitan `[publish]` y `[text]` de la configuración, y `DRIVE_INPUT_FOLDER_ID` y `REVIEW_EMAIL` de `.env.example`. 
- **FR-012**: El código de subida a YouTube ([PR #1](https://github.com/G00Z-G00Z/piano-video-pipeline/pull/1)) NO DEBE entrar a este repo; vive en [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts).

## Entidades

- **Pieza**: carpeta con `piece.toml`, MIDI y, opcionalmente, audio, partitura, narración y fondo.
- **Configuración del canal**: valores por defecto de todas las piezas.
- **Resultado**: video o cuadro, más avisos.

## Criterios de éxito

- **SC-001**: Desde el clon, una persona con Docker llega a su video siguiendo solo [Cómo usarlo](../../docs/uso.md).
- **SC-002**: Agregar una pieza requiere un `piece.toml` de unas 8 líneas y ningún cambio de código.
- **SC-003**: La primera tecla se enciende a menos de 2 cuadros (33 ms) del primer sonido (medido en el Arabesque: 7 ms).
- **SC-004**: Una pieza de un minuto a 1080p60 se genera en menos de 6 min sin GPU en un equipo de 12 hilos (medido: 5 min 49 s para 67 s).

## Supuestos

- El MIDI y el audio son de la misma toma, con tempo constante entre ambos.
- Repertorio para piano a dos manos; una sola parte en la partitura.
