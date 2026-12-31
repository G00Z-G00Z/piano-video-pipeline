# Especificación: video con pianista y miniatura

**Carpeta**: `specs/004-video-con-pianista` | **Creada**: 2026-12-31 | **Estado**: borrador, sin revisar por Edu; nada implementado

**Origen**: Edu (mensaje de voz, 2026-12-31): un spec nuevo para un pipeline donde se vea el pianista (Edu) y algunas notas cayendo en una zona, que además del video genere la miniatura, y que al terminarlo se agregue también al [segundo repo](https://github.com/G00Z-G00Z/piano-video-scripts).

Parte de la [CLI instalable](../002-cli-instalable/spec.md) y de la [carpeta de una pieza](../001-cli-de-video/contracts/carpeta-de-pieza.md). Una pieza sin cámara se sigue generando igual que hoy.

**Miniatura** (Edu, mensaje de voz, 2026-12-31): en la primera versión sale sola del render que ya existe, un cuadro con el título y el pianista al frente y las notas cayendo alrededor. Se construye aparte de este spec y aquí se reutiliza. La miniatura con las manos en el piano queda para una versión posterior.

## Cómo se ve

Disposición propuesta, en 1920×1080:

```text
+--------------------------------+
|  zona de notas cayendo         |
|  (con su teclado dibujado)     |
+--------------------------------+
|  video de Edu tocando          |
+--------------------------------+
```

La posición y el tamaño de cada zona se configuran en TOML (ver [Por confirmar](#por-confirmar)).

## Cómo se graba

El video del teléfono y el MIDI tienen que ser **la misma toma**: se graba con el teléfono fijo mientras el Clavinova registra el MIDI (y el audio, si se quiere). No hace falta empezar los dos a la vez: el programa busca el desfase con el sonido del video.

## Escenarios de usuario

### Historia 1: el video con Edu y las notas (P1)

1. **Dado** una pieza con MIDI y el video de la misma toma (`[camera] file = "camera.mp4"`), **cuando** corro `render`, **entonces** obtengo un MP4 donde se me ve tocando y las notas caen en su zona, cada una al sonar.
2. **Dado** que la pieza además tiene una grabación de audio (`audio.source = "file"`), **entonces** se oye esa grabación y no el micrófono del teléfono.
3. **Dado** `preview --at 20`, **entonces** veo ese cuadro compuesto sin generar todo el video.
4. **Dado** un video que no es la misma toma, **entonces** el programa lo dice y no genera nada.

### Historia 2: la miniatura (P1)

1. **Dado** `render` de una pieza con cámara, **entonces** además del video queda la misma miniatura automática que en una pieza sin cámara (título, pianista y notas cayendo), sin pasos extra.

### Historia 3: ajustar la composición (P2)

1. **Dado** otras medidas para las zonas, **entonces** el video y la vista previa las respetan.
2. **Dado** un recorte de la cámara, **entonces** se ve solo esa parte (para quitar lo que sobra del cuarto).
3. **Dado** `--camera-offset S`, **entonces** se usa ese desfase en lugar de buscarlo.

### Historia 4: en piano-video-scripts (P3, después de terminar lo anterior)

1. **Dado** el video de la cámara en la carpeta de Drive de la pieza, **cuando** corro `fetch`, **entonces** lo baja junto con el MIDI y el audio.
2. **Dado** un video generado con su miniatura, **cuando** corro `upload --to youtube`, **entonces** la sube como miniatura, salvo que `publish.toml` nombre otra.
3. **Dado** la confirmación antes de subir, **entonces** muestra qué miniatura va.

### Casos límite

- Video del teléfono con cuadros por segundo variables o con la rotación anotada en el archivo: sale derecho y sin desfasarse.
- El video empieza después de la primera nota o termina antes de la última: error que dice cuánto falta.
- Video sin sonido: se pide `--camera-offset`.
- El reloj del teléfono y el del piano no corren igual: la deriva se corrige en toda la pieza.
- La proporción de la cámara no coincide con su zona: se recorta, no se deforma.

## Requisitos funcionales

- **FR-001**: DEBE componer el video de la cámara y las notas cayendo en zonas definidas en TOML, con los mismos argumentos y capas de configuración de la CLI.
- **FR-002**: DEBE sincronizar la cámara con el MIDI de forma automática, con una desviación de 50 ms o menos, y permitir fijar el desfase a mano.
- **FR-003**: DEBE usar como sonido la grabación de la pieza o el sintetizado; el micrófono de la cámara sirve para sincronizar, y solo se oye si se pide.
- **FR-004**: DEBE conservar la portada, el crédito y las tarjetas de narración sin taparme las manos ni las notas.
- **FR-005**: `render` DEBE generar el video y la miniatura, reutilizando la miniatura automática del render.
- **FR-006**: Este spec NO DEBE crear una segunda forma de hacer miniaturas en esta versión.
- **FR-007**: Las notas DEBEN dibujarse con MIDIVisualizer y la composición hacerse con ffmpeg y libass (constitución, III).
- **FR-008**: `--json` DEBE incluir la ruta de la miniatura, igual que sin cámara.
- **FR-009**: Ningún video ni foto de Edu DEBE entrar a git; `.gitignore` DEBE cubrir también los formatos de teléfono (`.mov`).

## Criterios de éxito

- **SC-001**: De una toma a video y miniatura es un solo comando, sin editar nada a mano.
- **SC-002**: En el video no se nota desfase entre mis manos, las notas y el sonido.
- **SC-003**: Edu aprueba la composición viendo una vista previa antes de generar el primer video completo.

## Supuestos

- "Algunas notas cayendo en una zona" son todas las notas de la pieza, dentro de un área de la pantalla.
- La cámara es el teléfono, fijo, en horizontal y en una sola toma continua.
- El archivo de la cámara lo nombra `piece.toml`, como el MIDI y el audio.
- La miniatura automática se implementa antes que este spec; su formato y tamaño se definen ahí.

## Por confirmar

- Disposición: notas arriba y video abajo (propuesta), video a pantalla casi completa con un panel de notas, o notas cayendo sobre las teclas reales (cámara desde arriba y calibración; bastante más trabajo).

## Fuera de alcance

La miniatura con las manos en el piano (versión posterior), varias cámaras, cortes entre tomas, corrección de color, quitar el fondo del cuarto, video vertical (Reels) y subir desde este repo.
