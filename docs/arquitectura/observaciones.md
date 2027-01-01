# Observaciones

[← Arquitectura](README.md)

Límites conocidos del código actual.

| Tema | Qué pasa |
| --- | --- |
| Opciones de MIDIVisualizer | La lista de claves válidas y sus tipos se mantiene a mano para la versión 7.3; hay que actualizarla si se cambia de versión |
| Tamaño del texto | El ancho y el alto de las tarjetas y del crédito se estiman sin medir la fuente; con otra fuente conviene revisar con `preview` |
| Teclas negras | La posición horizontal de las teclas se calcula aparte de MIDIVisualizer y solo se usa para no tapar notas con texto |
| Disco temporal | Solo con `render.frames = "png"`: todos los cuadros quedan en disco antes de codificar |
| Velocidad | El dibujo es por CPU (`llvmpipe`) salvo que se active la GPU; la codificación es por CPU (x264), salvo con `render.encoder = "nvenc"` (aún sin publicar) |
| Versiones | La imagen fija MIDIVisualizer y `uv.lock`, pero no los paquetes de Debian |
| `preview` | Los efectos solo acumulan los 3 s anteriores al cuadro |
| Rutas en el comando instalado | Docker solo ve las carpetas montadas; un archivo nombrado en un TOML fuera de ellas necesita `--mount` |
| Versión de la imagen | `setup` descarga la de la versión del comando; con `--source`, si la versión construida es otra, lo avisa. La versión se escribe en dos archivos ([publicar](../docker.md#publicar-una-versión)) |
