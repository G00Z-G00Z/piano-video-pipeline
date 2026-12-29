# Cómo funciona el pipeline

[← Documentación](README.md)

Este es el diseño. Hoy existen la validación de la configuración y el render (pasos 4 a 7, [más abajo](#render)).

| Paso | Entrada | Salida | Fase 1 (desde el repo) | Fase 2 (automático) |
| --- | --- | --- | --- | --- |
| 1. Grabar | Mi interpretación | `.mid` | Yo, en el piano | Igual |
| 2. Obtener | `.mid` | Carpeta de la pieza | Carpeta local o descarga de Drive | [n8n](n8n-drive.md) detecta el archivo |
| 3. Guion | MIDI, comentarios | Guion ES + subtítulos EN | Claude; yo apruebo | Aprobación por correo |
| 4. Partitura | MusicXML | Imágenes de la partitura | Verovio | Igual |
| 5. Sincronizar | Partitura + MIDI | Tiempo de cada nota | Parangonar | Igual |
| 6. Audio | MIDI + soundfont, o audio grabado | `.wav` | FluidSynth, o ffmpeg + [alineación](#audio) | Igual |
| 7. Video | Imágenes, audio, texto | `.mp4` y miniatura | ffmpeg | Igual |
| 8. Revisar | `.mp4` | Aprobación o cambios | Yo, en el archivo generado | Por correo |
| 9. Publicar | Video aprobado | Video en YouTube | Comando del repo | n8n |

Los pasos 4 a 7 corren en el [contenedor](docker.md). Si no hay partitura, los pasos 4 y 5 se sustituyen por notas cayendo.

## Principio de diseño

El render no sabe nada de Drive, correo ni YouTube: recibe una carpeta con la pieza y [su configuración](configuracion.md) y produce archivos. Así se puede correr en mi laptop, en un servidor o en una función en la nube sin cambiar el código.

## Render

```bash
docker compose run --rm pipeline render pieces/arabesque              # usa video.mode
docker compose run --rm pipeline render pieces/arabesque --mode tiles # fuerza un modo
```

Sale `output/<pieza>/<pieza>.mp4`: 1920×1080, 60 fps, H.264 y AAC, audio con ganancia constante (pico real en −1 dBTP, sin compresión ni procesado dinámico). `--output` cambia la carpeta.

### Modo `score`: partitura sincronizada

1. **Ids:** se le pone un id a cada nota del MusicXML para que partitura y Verovio hablen de las mismas notas.
2. **Alinear:** [partitura](https://github.com/CPJKU/partitura) despliega las repeticiones y [Parangonar](https://github.com/sildater/parangonar) (`AutomaticNoteMatcher`) empareja cada nota tocada con una nota de la partitura.
3. **Mapa de tiempo:** de cada pareja sale un punto (segundo de la grabación → posición en negras). Las notas de un acorde se juntan en un punto y se tiran los que irían hacia atrás. Entre puntos se interpola.
4. **Dibujar:** Verovio graba la partitura en páginas del tamaño del video y da un mapa de tiempos con las repeticiones ya desplegadas. En cada cuadro se pintan de rojo las notas que suenan y se marca el compás actual; la página cambia sola.
5. **Video:** solo se dibuja una imagen por estado distinto (unas 270 en el Arabesque, medido a mano el 2026-12-29) y se repite en los cuadros que dura. ffmpeg une imagen y audio.

### Modo `tiles`: notas cayendo

Es el modo del Arabesque. Empieza con una [portada](configuracion.md#créditos). Teclado de 88 teclas abajo y notas que caen unos 3 s antes de sonar, con un color por mano, brillo y chispas al tocar, líneas guía de octava y de pulso, título que aparece al principio y al final, y barra de avance. Cada tecla se enciende en el cuadro más cercano al inicio de su nota (a 60 fps, error máximo de 8 ms).

- **Manos:** si la pieza tiene partitura, se toman del pentagrama con el mismo emparejamiento del modo `score`. Las notas sin pareja, o las piezas sin partitura, se separan por altura (debajo del do central, mano izquierda).
- **Estilo ([configuración](configuracion.md#estilo)):** el tema `calm` es sobrio; `vivid` da un color a cada altura (derecha de magenta a dorado, izquierda de violeta a verde), cielo nocturno en movimiento lento (luna, nebulosa, aurora, haces de luz, niebla, estrellas y motas), un teclado atenuado donde la tecla tocada brilla con núcleo claro, halo sobre las teclas vecinas y un resplandor corto al soltarla, haces de luz, ondas, chispas con estela y línea de golpe brillante. La tecla se enciende en el mismo cuadro de siempre; el resplandor solo alarga la salida. El Arabesque parte de `vivid` con la decoración `arabesque`: oro y turquesa sobre una lacería tenue que se ilumina muy despacio, con título y tarjetas en marfil y dorado.
- **Narración:** tarjetas a los lados, fuera de las teclas que toca la pieza ([configuración](configuracion.md#narración)).
- **Notas repetidas:** el bloque se corta un poco antes de la siguiente para que se vea el hueco.
- **Notas muy cortas:** duran al menos 0.12 s en pantalla.

## Audio

Hay dos fuentes ([cómo elegirlas](configuracion.md)):

- `synth`: FluidSynth sintetiza el MIDI. Los tiempos son los del MIDI.
- `file`: se usa un audio grabado. ffmpeg lo decodifica y se busca dónde cae el MIDI dentro de él: `segundo_audio = segundo_midi × escala + desfase`.

La estimación compara los ataques del audio con los inicios de las notas del MIDI:

1. Correlación sobre toda la pieza para hallar desfase y escala (tempo, hasta ±3 %).
2. Correlación por ventanas de unos 10 s; con sus desviaciones se afina la recta y se mide el residuo.
3. El log muestra desfase, escala, deriva, confianza (correlación mediana) y el residuo de cada ventana.

Si la confianza es menor de 0.2 o el residuo (RMS) pasa de 50 ms, el render falla: parece otra toma. Con confianza menor de 0.35, alguna ventana a más de 25 ms o una escala a más de 0.5 % de 1, solo avisa. `audio.offset` (o `--audio-offset`) salta la estimación.

El audio nunca se recorta: si la primera nota suena muy pronto, el video empieza unos segundos antes, en silencio, para que las notas alcancen a caer.

### Resultado con el Arabesque (2026-12-29)

Cifras medidas a mano; pueden cambiar con otra grabación o versión de las librerías.

- Grabación: desfase −1.954 s, escala 1.000001, confianza 0.90, residuos por ventana de 2 ms o menos.
- Prueba con audio de FluidSynth: al agregar 2.5 s de silencio, el desfase estimado cambió 2.500 s; el error absoluto es de unos 9 ms.
- En el video, el primer sonido está en 3.512 s y la primera tecla encendida en 3.500 s.
- Parangonar emparejó las 473 notas tocadas; la partitura desplegada tiene 480 (7 sin pareja).
- El audio grabado llega a −28 LUFS y −9.5 dBTP; con la ganancia constante queda más bajo que los −14 LUFS habituales en YouTube, a cambio de conservar la dinámica.
- El render en `tiles` con el tema `vivid` a 60 fps tarda unos 3 min 20 s en la prueba (medido a mano).

### Limitaciones

- Se quitan la indicación de metrónomo y el nombre de la parte porque no se dibujan bien.
- Sin partitura, la separación de manos es por altura y falla en notas cerca del do central.
- La alineación de audio supone un desfase y un tempo constantes; no corrige cortes ni cambios de velocidad dentro del archivo.
- Si la grabación se sale mucho de la partitura (otra versión, saltos), la alineación no está probada.
- La partitura del Arabesque no trae dinámicas, digitación, ligaduras ni staccato (ver `pieces/arabesque/SOURCE.md`).
