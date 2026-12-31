# Especificación: separar las manos sin partitura (`smart`)

**Carpeta**: `specs/006-manos-smart` | **Creada**: 2026-12-31 | **Estado**: implementada y publicada en la versión 0.5.0

[Plan](plan.md) | [Tareas](tasks.md) | [Configuración](../../docs/configuracion.md#separación-de-manos)

**Origen**: Edu (2026-12-31), tras probar la Ballade: separar por altura (`pitch`, debajo del do central es la izquierda) puso 108 de 860 notas en la otra mano y hubo que improvisar un script para esa pieza. Pidió mejorarlo en el pipeline o como opción.

Amplía la separación de manos de la [CLI](../001-cli-de-video/spec.md) y de su [contrato](../002-cli-instalable/contracts/cli.md).

## Escenarios de usuario

### Historia 1: estimar las manos sin partitura (P1)

1. **Dado** una pieza sin partitura y `split = "smart"` (o `--hands smart`), **entonces** cada nota recibe una mano según lo tocado, aunque las manos crucen el do central.
2. **Dado** una partitura usable, **entonces** manda la partitura y `smart` solo decide las notas que no emparejan.
3. **Dado** `auto`, `pitch` u `off`, **entonces** nada cambia respecto a antes.

### Historia 2: corregir a mano un pasaje (P1)

1. **Dado** `[[style.hands.section]]` con `start`, `end` y `split`, **entonces** en ese tramo las notas debajo de `split` son de la izquierda y el resto de la derecha, sobre lo que hayan dicho la partitura o el modo.
2. **Dado** `split = "off"`, **entonces** las secciones no se aplican.
3. **Dado** una sección con claves desconocidas, tiempos al revés, un `split` que no es una nota MIDI o que se encima con otra, **entonces** `validate` lo dice en español.

### Casos límite

- Una mano que salta o cruza sobre la otra, o dos voces repartidas entre las manos: `smart` puede equivocarse; se corrige con secciones.
- Un corte por altura no puede expresar un tramo donde las manos se cruzan.

## Requisitos funcionales

- **FR-001**: `smart` DEBE decidir solo con el inicio, la duración y la altura de las notas tocadas.
- **FR-002**: El mismo MIDI DEBE dar siempre el mismo reparto.
- **FR-003**: En cada acorde, la izquierda DEBE recibir las notas graves y la derecha las agudas.
- **FR-004**: `start` y `end` DEBEN ser segundos de la pieza (0 = primera nota), como en la narración.
- **FR-005**: Las correcciones DEBEN vivir en la configuración de la pieza, sin scripts por canción.

## Cómo se mide en una pieza nueva

`smart` es una estimación, así que cada pieza nueva se mide:

- **Con una partitura de referencia** (dos pentagramas, licencia libre), que dice la mano correcta:

  ```bash
  uv run python tools/eval_hands.py ruta/score.musicxml        # --bpm N si la partitura no trae tempo
  ```

  Imprime cuántas notas quedan en la mano equivocada con `pitch` y con `smart`. Las notas salen de la partitura, así que mide el algoritmo, no la grabación.
- **Sin partitura**: generar vistas previas de los pasajes difíciles (manos cerca, saltos, acordes grandes), que Edu diga qué está mal, y corregirlo con secciones. El número de secciones que hicieron falta es la medida.

En los dos casos se anota la pieza y el resultado en la tabla de abajo.

| Pieza | Notas | `pitch` | `smart` | Referencia |
| --- | --- | --- | --- | --- |
| Arabesque | 480 | 188 (39 %) | 4 (0.8 %) | Partitura de Mutopia |
| Ballade | 860 | 108 (13 %) | 2 (0.2 %) | Reparto hecho por Claude y aceptado por Edu |

Piezas que **no** se usaron para ajustar, medidas el 2026-12-31 con las partituras que trae [music21](https://pypi.org/project/music21/) 10.5.3 (no se copian a este repo):

| Pieza | Notas | `pitch` | `smart` | Archivo en `music21/corpus/` |
| --- | --- | --- | --- | --- |
| Joplin, *Maple Leaf Rag* | 2312 | 370 (16 %) | 32 (1.4 %) | `joplin/maple_leaf_rag.mxl` |
| Mozart, K. 545, exposición | 191 | 36 (19 %) | 9 (4.7 %) | `mozart/k545/movement1_exposition.mxl` |
| Chopin, Mazurka op. 6 n.º 2 | 787 | 148 (19 %) | 70 (8.9 %) | `chopin/mazurka06-2.krn` (sin desplegar repeticiones) |
| Schoenberg, op. 19 n.º 2 | 92 | 51 (55 %) | 49 (53 %) | `schoenberg/opus19/movement2.mxl` |
| Schoenberg, op. 19 n.º 6 | 53 | 15 (28 %) | 14 (26 %) | `schoenberg/opus19/movement6.mxl` |

Los pesos no se cambiaron después de medir.

## Criterios de éxito

- **SC-001**: En una pieza con partitura de referencia, `smart` se equivoca en menos notas que `pitch`. **Cumplido** en las siete piezas medidas.
- **SC-002**: Propuesto, sin aprobar por Edu: menos de 2 % de notas equivocadas en una pieza que no se usó para ajustar. **No se cumple** en general: solo en una de las cinco.

## Límites de lo medido

Los pesos se ajustaron mirando estas dos piezas y son sensibles: con valores cercanos hubo hasta 23 errores. La referencia de la Ballade usa criterios parecidos a los de `smart`, así que la favorece. En piezas nuevas el error va de 1 % a 9 % en música tonal, y en música donde las manos se enciman (Schoenberg) casi no mejora a `pitch`. Todo se midió con notas de partitura, no con grabaciones. Si hay una partitura libre, sigue siendo mejor usarla.

## Fuera de alcance

Aprender de las correcciones, digitación, usar el pedal o la fuerza de las notas, y cortes distintos de "graves a la izquierda".
