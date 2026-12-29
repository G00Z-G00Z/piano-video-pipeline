# Observaciones

[← Arquitectura](README.md)

Cosas raras o frágiles vistas al documentar. Las rutas sin carpeta son de `src/piano_video/`. No son propuestas de cambio.

"Comprobado" significa que se reprodujo al correr el programa. El resto se verificó leyendo el código.

## Comportamiento

| Dónde | Qué pasa |
| --- | --- |
| `render.py:165` | En `tiles`, un nombre de partitura mal escrito no da error ni aviso: las manos se separan por altura y desaparecen las líneas de pulso. Comprobado |
| `config.py:47-95` | Fuera de `style`, las claves desconocidas se ignoran. Por ejemplo, `video.fpss = 3` pasa `validate`. Comprobado |
| `cli.py:79` y `config.py:100` | `--audio OTRO_ARCHIVO` conserva el `audio.offset` y el `audio.scale` que tenga `piece.toml`, aunque sean de otra grabación |
| `render.py:105-106` | Con audio de archivo, `audio.scale` sin `audio.offset` se ignora sin aviso |
| `render.py:168` | Solo se atrapa `ValueError` al alinear la partitura en `tiles`; otro tipo de error detiene el render |
| `audio.py:85`, `audio.py:100` | `pad_wav` supone WAV de 16 bits y no lo comprueba |
| `text.py:47` | Si faltan las fuentes se usa la de Pillow sin avisar, así que el video fuera de Docker puede verse distinto |
| `cli.py:14`, `config.py:107` | Las rutas por defecto dependen de la carpeta actual, y la carpeta de temas se deduce de la de `--config` |
| `tiles.py:555`, `tiles.py:564`, `tiles.py:628`, `tiles.py:674` | En cada cuadro se recorren todas las notas varias veces |
| `tiles.py:173-180` | Las cachés de imágenes no tienen límite de tamaño |
| `ci.yml:17-21` | CI no genera ningún cuadro ni video con la imagen Docker; las pruebas no ejercitan Verovio ni una alineación real |

## Archivos y configuración

| Dónde | Qué pasa |
| --- | --- |
| `config/pipeline.toml:11` | El modo por defecto es `score`, pero la única pieza lo cambia a `tiles` |
| `config.py:67-72` | `text.language`, `text.subtitles` y `publish.privacy` son obligatorias y no hacen nada |
| `pyproject.toml:14` | `tqdm` está declarada y no se usa |
| `.env.example:2-3` | Variables que ningún código lee |
| `pieces/arabesque/SOURCE.md:9` | La conversión de la partitura usó un script que no está en el repo, así que no se puede repetir desde aquí |
| `config/pipeline.toml:5` | Hay un nombre de persona como valor por defecto. Quien reutilice el repo debe cambiarlo |

## Documentos que no coinciden con el código

| Dónde | Qué dice | Qué hace el código |
| --- | --- | --- |
| `docs/pipeline.md:75` | El primer sonido está en 3.512 s y la primera tecla en 3.500 s | Con la portada actual, la primera nota del Arabesque no suena antes de 6.5 s (`render.py:84-88`). Comprobado con un MIDI sintético: entrada de 6.52 s |
| `docs/pipeline.md:15` | La salida incluye una miniatura | No se genera ninguna |
| `docs/plan.md:71` | La sincronización partitura y MIDI no está probada | `docs/pipeline.md` y `docs/investigacion.md` dicen que ya se probó |
| `docs/plan.md:22-29` | Todos los requisitos sin marcar | Varios ya funcionan (render, Docker, notas cayendo) |
| `docs/configuracion.md:131` | Los colores del título y las tarjetas no se configuran | `hands.*.accent` cambia la línea del título y la barra de las tarjetas (`docs/configuracion.md:81`) |
| `docs/configuracion.md:176` | `--mode`, `--audio` y `--audio-offset` sobrescriben "esa corrida" | `preview` solo admite `--mode` (`cli.py:34-38`) |
| `odd/tasks/arabesque-video-v2.md:30` | "Not committed" | El trabajo está en git |

## No se pudo comprobar

- La imagen Docker: no se construyó.
- El render con la grabación real: no está en git. Las cifras de `docs/pipeline.md` sobre ella (473 notas, confianza 0.90, 3 min 20 s) no se pudieron repetir.
- El audio con FluidSynth real y las fuentes exactas de la imagen.
- El aspecto visual del video: no se revisaron los cuadros a ojo.
- Las fuentes históricas citadas en `docs/guion-arabesque.md`.
