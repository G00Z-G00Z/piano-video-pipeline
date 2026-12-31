# Plan: miniatura automática

**Spec**: [spec.md](spec.md) | **Contrato**: [contracts/miniatura.md](contracts/miniatura.md) | **Fecha**: 2026-12-31

## Contexto técnico

Las mismas herramientas del video: MIDIVisualizer dibuja las notas, libass el texto y ffmpeg escala y guarda el JPG. No hay dependencias nuevas.

## Diseño

| Capa | Qué hace |
| --- | --- |
| `domain/thumbnail` | Elige el momento (`busiest_time`) y el tamaño del texto (`layout_cover`) |
| `application/thumbnail` | Dibuja el momento elegido y compone; lo usan `render` y `thumbnail` |
| `adapters/ass`, `adapters/ffmpeg` | Texto de la portada; escalar y guardar el JPG |

- **Momento:** el cuadro con más notas en pantalla. Una nota cuenta desde que entró un 10 % (una punta no se ve) hasta que termina de sonar; las teclas fuera del teclado no cuentan. Empates: más teclas pisadas y, después, el primero. Si ninguna nota cae en el teclado, se usan todas, así que siempre hay un cuadro.
- **Pocos cuadros:** se dibujan los 3 s anteriores al momento (como `preview`, para que haya destellos y partículas) y se usa el último. `render` no hace una segunda pasada del video.
- **Tamaño:** MIDIVisualizer dibuja a 1920×1080 y ffmpeg lo reduce a 1280×720, así los efectos se ven como en el video y la miniatura es 16:9 aunque `video.width` y `video.height` sean otros.
- **Texto:** el título, el compositor y el pianista con la fuente y los colores de `style.text`, con los tamaños aumentados para leerse en un teléfono. Un título largo se parte en líneas y se reduce si pasa de 3 líneas o no cabe arriba del teclado.
- **Peso:** JPG a calidad `-q:v 2`; en las pruebas pesa unos 110 KB, muy por debajo de 2 MB.

## Decisión: la miniatura no depende del audio

La miniatura se calcula en el reloj del MIDI, sin la escala ni el desfase de la grabación. Así:

- `thumbnail` solo necesita el MIDI (ni audio ni soundfont), útil para revisar la portada antes de tener la toma.
- `render` y `thumbnail` dan la misma imagen con los mismos argumentos, también cuando la grabación va a otra velocidad que el MIDI. El CI compara los dos archivos.

A cambio, la miniatura puede no coincidir al milisegundo con un cuadro del video cuando la grabación tiene otra escala; no se nota.

## Revisión de la constitución

I: se enmienda para incluir la miniatura en la salida. III: notas de MIDIVisualizer y texto de libass. IV: sin configuración nueva; usa `style.text`. VI: `thumbnail` revisa lo mismo que `render` antes de dibujar.
