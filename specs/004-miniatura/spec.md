# Especificación: miniatura automática

**Carpeta**: `specs/004-miniatura` | **Creada**: 2026-12-31 | **Estado**: aprobada por Edu; implementada en la versión 0.4.0

[Plan](plan.md) | [Tareas](tasks.md) | [Contrato](contracts/miniatura.md)

**Origen**: Edu (mensajes de voz, 2026-12-31): que la miniatura sea parte del pipeline y salga sola de lo que ya genera el render: el título y el pianista al frente y las notas cayendo alrededor, de preferencia en el momento con más notas. Además, un comando para generar solo la miniatura.

Parte de la [CLI instalable](../002-cli-instalable/spec.md). El [video con pianista](../005-video-con-pianista/spec.md) es un spec aparte, para después.

## Escenarios de usuario

### Historia 1: la miniatura sale con el video (P1)

1. **Dado** `render` de una pieza, **entonces** junto al video queda `<pieza>.jpg` con el título y el pianista al frente y las notas cayendo alrededor, sin pasos extra.
2. **Dado** el MIDI de la pieza, **entonces** el fondo es el momento con más notas en pantalla.
3. **Dado** que ese momento no se puede calcular, **entonces** usa cualquier otro cuadro con notas y la miniatura sale igual.

### Historia 2: generar solo la miniatura (P1)

1. **Dado** `piano-video thumbnail PIEZA`, **entonces** obtengo la misma miniatura que daría `render` con los mismos argumentos, sin generar el video.

### Casos límite

- Título largo: se parte en líneas sin salirse.
- Pieza sin pianista configurado: la miniatura lleva solo el título y el compositor.

## Requisitos funcionales

- **FR-001**: `render` DEBE generar el video y la miniatura, sin pedir nada más.
- **FR-002**: DEBE haber un comando `thumbnail PIEZA` que genere solo la miniatura, con los mismos argumentos, capas de configuración, `--output`, `--json` y códigos de salida que los demás comandos.
- **FR-003**: La miniatura DEBE ser JPG de 1280×720 y de menos de 2 MB, con el nombre `<pieza>.jpg` en la carpeta de salida.
- **FR-004**: Las notas DEBEN dibujarse con MIDIVisualizer y el texto con libass (constitución, III).
- **FR-005**: `--json` DEBE incluir la ruta de la miniatura.

## Criterios de éxito

- **SC-001**: No hay que editar nada a mano.
- **SC-002**: El título se lee en el tamaño en que YouTube muestra la miniatura en un teléfono.

## Supuestos

- En el video, la portada desaparece antes de que entren las notas, así que la miniatura se compone: un cuadro de notas sin texto, más el título y el pianista encima.
- El comando se llama `thumbnail`, en inglés como `render` y `preview` (Edu propuso "create miniatura o algo así").
- La constitución (I) dice que la salida incluye la miniatura.
- [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts) la sube; para eso hay que publicar una versión nueva de la CLI y fijarla allá.

## Fuera de alcance

La miniatura con las manos en el piano (versión posterior) y subirla a YouTube (es de piano-video-scripts).
