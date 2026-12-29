# Cómo funciona el pipeline

[← Documentación](README.md)

Este es el diseño. De los pasos de abajo, hoy solo existe la validación de la configuración.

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
