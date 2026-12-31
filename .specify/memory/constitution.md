# Constitución de piano-video-pipeline

Reglas que todo spec, plan y cambio de este repo tiene que cumplir. Las propias de Drive y YouTube están en la [constitución de piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts/blob/main/.specify/memory/constitution.md).

## Principios

### I. El repo solo genera videos

Entra la carpeta de una pieza y sale un MP4 con su miniatura JPG (o solo la miniatura, un cuadro o una validación). El pipeline no sabe nada de Drive, YouTube, correo ni n8n, y no guarda credenciales de terceros. Lo demás vive en [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts).

### II. Un núcleo, dos entradas

La línea de comandos y el servicio HTTP llaman al mismo caso de uso, con las mismas validaciones y la misma configuración. Nada de lo que haga el servicio se reimplementa aparte.

### III. No dibujar lo que ya dibuja otro

El dibujo, el texto, la síntesis y el emparejamiento de partitura usan herramientas externas (MIDIVisualizer, ffmpeg y libass, FluidSynth, Parangonar). El código propio se limita a configurar, sincronizar y ordenar.

### IV. Todo en Docker y configurable

Para usarlo basta Docker. Lo que cambia entre usuarios (nombre, carpetas, estilo, puertos, tokens) va en TOML o en variables de entorno, nunca en el código.

### V. Repo público

Sin credenciales, correos, identificadores de cuentas ni grabaciones en git. Partituras, imágenes y soundfonts solo con licencia que permita redistribuirlos, anotada junto al archivo.

### VI. Fallar antes de dibujar

Un render tarda minutos. Los errores de configuración y de archivos se detectan antes, con un mensaje que dice qué hacer.

## Calidad

- `domain` no lee archivos ni ejecuta programas; `application` habla con el exterior solo por puertos.
- Las reglas nuevas llevan prueba con pytest. El CI corre las pruebas y un render mínimo real.
- Documentación y specs en español; código, comentarios y commits en inglés.

## Gobierno

- Ningún video se publica sin que Edu lo haya visto.
- Los specs describen el comportamiento. Si el código cambia de comportamiento, su spec cambia en el mismo commit.
- Cada spec marca su estado (implementado, pendiente) y sus supuestos por confirmar.

**Versión**: 1.1.0 | **Ratificada**: pendiente de Edu | **Última enmienda**: 2026-12-31
