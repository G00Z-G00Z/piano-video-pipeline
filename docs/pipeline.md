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
| 6. Audio | MIDI + soundfont | `.wav` | FluidSynth | Igual |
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

Sale `output/<pieza>/<pieza>.mp4`: 1920×1080, 30 fps, H.264 y AAC, audio normalizado a −14 LUFS. `--output` cambia la carpeta.

### Modo `score`: partitura sincronizada

1. **Ids:** se le pone un id a cada nota del MusicXML para que partitura y Verovio hablen de las mismas notas.
2. **Alinear:** [partitura](https://github.com/CPJKU/partitura) despliega las repeticiones y [Parangonar](https://github.com/sildater/parangonar) (`AutomaticNoteMatcher`) empareja cada nota tocada con una nota de la partitura.
3. **Mapa de tiempo:** de cada pareja sale un punto (segundo de la grabación → posición en negras). Las notas de un acorde se juntan en un punto y se tiran los que irían hacia atrás. Entre puntos se interpola.
4. **Dibujar:** Verovio graba la partitura en páginas del tamaño del video y da un mapa de tiempos con las repeticiones ya desplegadas. En cada cuadro se pintan de rojo las notas que suenan y se marca el compás actual; la página cambia sola.
5. **Video:** solo se dibuja una imagen por estado distinto (unas 270 en el Arabesque, medido a mano el 2026-12-29) y se repite en los cuadros que dura. ffmpeg une imagen y audio de FluidSynth.

### Modo `tiles`: notas cayendo

Teclado de 88 teclas abajo y notas que caen 3 s antes de sonar. Las manos se separan por altura: debajo del do central es mano izquierda (naranja), lo demás derecha (azul).

### Resultado con el Arabesque (2026-12-29)

Cifras medidas a mano en la corrida del Arabesque del 2026-12-29; no son una prueba automática y pueden cambiar con otra grabación o versión de las librerías.

- Parangonar emparejó las 473 notas tocadas; la partitura desplegada tiene 480 (7 sin pareja). La grabación sí toca las repeticiones.
- Revisión: cada 0.25 s, la nota pintada coincide con la última tocada en 212 de 216 muestras.
- Tarda unos 2 minutos en `score` y medio minuto en `tiles`.

### Limitaciones

- Se quitan la indicación de metrónomo y el nombre de la parte porque no se dibujan bien.
- La separación de manos en `tiles` es por altura y falla en notas cerca del do central.
- Si la grabación se sale mucho de la partitura (otra versión, saltos), la alineación no está probada.
- La partitura del Arabesque no trae dinámicas, digitación, ligaduras ni staccato (ver `pieces/arabesque/SOURCE.md`).
