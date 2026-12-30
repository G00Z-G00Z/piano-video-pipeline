# Observaciones

[← Arquitectura](README.md)

Límites conocidos del código actual.

| Tema | Qué pasa |
| --- | --- |
| Opciones de MIDIVisualizer | Una clave mal escrita en `[style.visualizer]` se ignora sin aviso, y un valor de tipo equivocado lo hace fallar al renderizar, no en `validate` |
| Tamaño del texto | El ancho y el alto de las tarjetas y del crédito se estiman sin medir la fuente; con otra fuente conviene revisar con `preview` |
| Teclas negras | La posición horizontal de las teclas se calcula aparte de MIDIVisualizer y solo se usa para no tapar notas con texto |
| Disco temporal | Se guardan todos los cuadros como PNG antes de codificar |
| Velocidad | El dibujo es por CPU (`llvmpipe`) salvo que se active la GPU; la codificación siempre es por CPU |
| Versiones | La imagen fija MIDIVisualizer y `uv.lock`, pero no los paquetes de Debian |
| `preview` | Los efectos solo acumulan los 3 s anteriores al cuadro |
| Claves sin uso | `text.language`, `text.subtitles` y `publish.privacy` se aceptan y no hacen nada |
| Nombre por defecto | `config/pipeline.toml` trae el nombre del pianista; quien reutilice el repo debe cambiarlo |
