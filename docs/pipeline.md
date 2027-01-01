# Cómo funciona el pipeline

[← Documentación](README.md)

Este es el diseño. Hoy existen la validación de la configuración, el render y la miniatura (pasos 4 a 7, [más abajo](#render)).

| Paso | Entrada | Salida | Fase 1 (desde el repo) | Fase 2 (automático) |
| --- | --- | --- | --- | --- |
| 1. Grabar | Mi interpretación | `.mid` y audio | Yo, en el piano | Igual |
| 2. Obtener | Grabación | Carpeta de la pieza | Carpeta local o descarga de Drive | n8n detecta el archivo ([plan](plan.md#después)) |
| 3. Guion | MIDI, comentarios | Guion ES + subtítulos EN | Claude; yo apruebo | Aprobación por correo |
| 4. Manos | Partitura MusicXML (opcional) + MIDI | Mano de cada nota | Parangonar | Igual |
| 5. Audio | MIDI + soundfont, o audio grabado | `.wav` | FluidSynth, o ffmpeg + [alineación](#audio) | Igual |
| 6. Notas | MIDI + fondo + opciones | Cuadros | MIDIVisualizer | Igual |
| 7. Video y miniatura | Cuadros, texto, audio | `.mp4` y `.jpg` | ffmpeg + libass | Igual |
| 8. Revisar | `.mp4` | Aprobación o cambios | Yo, en el archivo generado | Por correo |
| 9. Publicar | Video aprobado | Video en YouTube | [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts) | n8n |

Los pasos 4 a 7 corren en el [contenedor](docker.md). Este repo llega hasta el paso 7; la subida vive en piano-video-scripts.

## Principio de diseño

El render no sabe nada de Drive, correo ni YouTube: recibe una carpeta con la pieza y [su configuración](configuracion.md) y produce archivos. El dibujo lo hacen herramientas externas; el [código](arquitectura/README.md) decide los tiempos y las conecta.

## Render

```bash
piano-video render mi-pieza
```

(O, desde el clon, `docker compose run --rm pipeline render pieces/arabesque`.) Sale `output/<pieza>/<pieza>.mp4`: H.264 (BT.709) y AAC, al tamaño y cuadros por segundo de la configuración (1920×1080 a 60 fps), con el audio a ganancia constante (pico real en −1 dBTP, sin compresión). `--output` cambia la carpeta.

1. **Notas:** se leen del MIDI con su pedal.
2. **Manos:** según [`style.hands.split`](configuracion.md#separación-de-manos). [Parangonar](https://github.com/sildater/parangonar) empareja cada nota tocada con la partitura; el pentagrama dice la mano (las notas sin pareja, por altura). Sin partitura utilizable, `auto` no separa las manos, `pitch` las separa por altura y `smart` las estima con lo tocado; `off` nunca las separa. Las secciones `[[style.hands.section]]` corrigen el resultado. La mano se escribe como canal MIDI (derecha 0, izquierda 1).
3. **Tiempos:** el MIDI se escala a la velocidad de la grabación y se decide cuánto antes empieza el video ([relojes](arquitectura/flujos.md#relojes)).
4. **Texto:** se escribe un archivo de subtítulos ASS con la portada, el crédito y las tarjetas.
5. **Dibujo:** MIDIVisualizer corre sin pantalla y dibuja el fondo, el teclado, las notas y los efectos; los cuadros pasan crudos a ffmpeg por una tubería ([`render.frames`](configuracion.md#cómo-se-produce-el-video)). Si una tecla se repite, se suelta 30 ms antes para que se vean los dos golpes.
6. **Composición:** ffmpeg pone el texto sobre los cuadros, coloca y mide el audio y codifica.

7. **Miniatura:** `<pieza>.jpg`, el momento con más notas en pantalla con el título y el pianista al frente. `piano-video thumbnail` genera solo esto ([cómo](uso.md#miniatura)).

`preview --at SEGUNDOS` hace lo mismo para un solo cuadro (dibuja los 3 s anteriores para que los efectos se vean iguales).

## Audio

Hay dos fuentes ([cómo elegirlas](configuracion.md)):

- `synth`: FluidSynth sintetiza el MIDI. Los tiempos son los del MIDI.
- `file`: se usa un audio grabado. ffmpeg lo decodifica y se busca dónde cae el MIDI dentro de él: `segundo_audio = segundo_midi × escala + desfase`.

La estimación compara los ataques del audio con los inicios de las notas del MIDI:

1. Correlación sobre toda la pieza para hallar desfase y escala (tempo, hasta ±3 %).
2. Correlación por ventanas de unos 10 s; con sus desviaciones se afina la recta y se mide el residuo.
3. El log muestra desfase, escala, deriva, confianza (correlación mediana) y el residuo de cada ventana.

Si la confianza es menor de 0.2 o el residuo (RMS) pasa de 50 ms, el render falla: parece otra toma. Con confianza menor de 0.35, alguna ventana a más de 25 ms o una escala a más de 0.5 % de 1, solo avisa. `audio.offset` (o `--audio-offset`) salta la estimación.

El audio se atrasa o se le recorta el principio (antes de la primera nota) para que la primera nota caiga donde toca, después de la portada.

### Resultado con el Arabesque

Cifras medidas a mano el 2026-12-29 en una laptop de 12 hilos; pueden cambiar con otra grabación, equipo o versión de las librerías.

- Grabación: desfase −1.954 s, escala 1.000001, confianza 0.90, residuos por ventana de 2 ms o menos.
- Parangonar emparejó las 473 notas tocadas; la partitura desplegada tiene 480.
- En el video, la primera tecla se enciende a los 6.700 s y el primer sonido está en 6.707 s.
- El video dura 66.75 s (4005 cuadros), y con `render.frames = "png"` (el único camino hasta la 0.4.0) tardaba unos 6 min y usaba unos 0.55 GB de disco temporal. Con la tubería casi no usa disco ([medidas](uso.md#cuadros-por-tubería-contra-png)).
- El audio queda en −19.7 LUFS, más bajo que los −14 LUFS habituales en YouTube, a cambio de conservar la dinámica.

### Limitaciones

- La alineación de audio supone un desfase y un tempo constantes; no corrige cortes ni cambios de velocidad dentro del archivo.
- La separación por altura (`split = "pitch"` sin partitura, y las notas sin pareja) falla en notas cerca del do central.
- Si la grabación se sale mucho de la partitura (otra versión, saltos), el emparejamiento no está probado.
- La partitura del Arabesque no trae dinámicas, digitación, ligaduras ni staccato (ver `pieces/arabesque/SOURCE.md`).
