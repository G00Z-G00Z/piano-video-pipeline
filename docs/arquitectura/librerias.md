# Código propio y librerías

[← Arquitectura](README.md)

Las líneas son aproximadas e incluyen comentarios y líneas en blanco. El total de `src/` es de 2718 líneas; las pruebas suman 828.

## Qué hace cada parte

| Parte | Hecho a mano | Líneas | Librerías y programas que usa |
| --- | --- | --- | --- |
| Línea de comandos | Comandos, opciones y mensajes | 100 | `argparse` |
| Configuración | Leer TOML, combinar capas, validar tipos y rangos, archivos faltantes | 135 | `tomllib` |
| Temas | Esquema de estilo, validadores, combinación de capas, colores por altura | 260 | `tomllib`, `colorsys` |
| Orquestación | Orden del pipeline, tiempos de entrada y duración | 235 | numpy |
| Leer MIDI y audio | Envoltorios de FluidSynth y ffmpeg, silencio y fundidos en WAV | 110 | `partitura`, FluidSynth, ffmpeg, `wave`, numpy |
| Alineación audio y MIDI | Flujo espectral, correlación por FFT, ventanas, ajuste y umbrales | 210 | numpy |
| Alineación partitura y MIDI | Mapa de tiempo y manos | 85 | `parangonar`, `partitura`, numpy |
| Codificación | Tubería a ffmpeg, archivo temporal, medición de pico y ganancia | 125 | ffmpeg (`libx264`, AAC, `ebur128`) |
| Partitura en pantalla | Ids de notas, estado por instante, pintar notas y compás, limpiar SVG | 185 | `verovio`, `lxml`, `cairosvg`, Pillow |
| Notas cayendo: geometría y capas fijas | Manos, teclado de 88 teclas, fondo | 195 | Pillow, numpy |
| Notas cayendo: títulos y crédito | Encabezados, portada y crédito | 145 | Pillow |
| Notas cayendo: efectos e imágenes pequeñas | Bloques, teclas encendidas, halos, chispas, haces, ondas | 145 | Pillow, numpy |
| Notas cayendo: composición por cuadro | Animación, capas, barra de progreso | 190 | Pillow, numpy |
| Narración | Leer y validar tarjetas, partir líneas, fundidos, dibujar el panel | 165 | Pillow, `tomllib` |
| Cielo nocturno | Ruido fractal, luna, aurora, estrellas, motas | 190 | numpy, Pillow |
| Decoración arabesca | Lacería, cenefa y luces | 120 | numpy, Pillow |
| Fuentes y texto | Buscar fuentes del sistema, estrellas, encabezado | 65 | Pillow |

## Dependencias declaradas en `pyproject.toml`

| Dependencia | Versión en `uv.lock` | ¿Se importa? | Dónde |
| --- | --- | --- | --- |
| `cairosvg` | 2.9.1 | Sí | `score.py` |
| `lxml` | 6.2.1 | Sí | `score.py` |
| `numpy` | 2.6.0 | Sí | casi todo el render |
| `parangonar` | 3.4.2 | Sí | `sync.py` |
| `partitura` | 1.9.1 | Sí | `sync.py`, `audio.py` |
| `pillow` | 13.0.0 | Sí | `tiles.py`, `narration.py`, `night.py`, `arabesque.py`, `text.py`, `score.py`, `render.py` |
| `tqdm` | 4.70.2 | **No** | en ningún archivo |
| `verovio` | 6.5.0 | Sí | `score.py` |

- Desarrollo: `pytest`.
- Construcción del paquete: `uv_build`.
- Llegan de forma indirecta, entre otras: `scipy`, `pandas`, `matplotlib` y `joblib` (por `parangonar`), `mido` (por `partitura`). El código del repo no las importa. El `Dockerfile` define `MPLCONFIGDIR` para la caché de `matplotlib`.

## Programas y archivos del sistema

| Qué | Para qué |
| --- | --- |
| `ffmpeg` | Decodificar audio, medir el pico y codificar el video |
| `fluidsynth` y `fluid-soundfont-gm` | Sintetizar el MIDI (solo con `audio.source = "synth"`) |
| `libcairo2` | La usa `cairosvg` (modo `score`) |
| `fonts-dejavu-core`, `fonts-ebgaramond` | Texto en pantalla |
