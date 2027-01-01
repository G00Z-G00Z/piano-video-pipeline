# Arquitectura

[← Documentación](../README.md)

`piano-video` es un programa de línea de comandos en Python que convierte la grabación MIDI de una pieza en un `.mp4` y su miniatura `.jpg`. No dibuja: coordina herramientas externas. Corre dentro de una imagen de Docker; en tu equipo, un comando pequeño (`launcher/`) monta las carpetas y la ejecuta.

| Quién | Qué hace |
| --- | --- |
| [MIDIVisualizer](https://github.com/kosua20/MIDIVisualizer) | Fondo, teclado, notas que caen y efectos (cuadros crudos; con un parche propio en `docker/`) |
| ffmpeg + libass | Portada, crédito y tarjetas; audio; video final |
| FluidSynth | Sintetiza el MIDI cuando no hay audio grabado |
| partitura + Parangonar | Emparejan la partitura con la interpretación para saber la mano de cada nota |
| Este repo | Configuración, tiempos, sincronía del audio, manos, posición del texto y orden |

## Capas

```mermaid
flowchart TD
    CLI["cli.py: arma las piezas"] --> APP["application: caso de uso y puertos"]
    CLI --> AD["adapters: TOML, MIDI, partitura, ffmpeg, FluidSynth, MIDIVisualizer, ASS"]
    APP --> DOM["domain: reglas y modelos"]
    AD --> DOM
```

- **`domain`** no lee archivos ni ejecuta programas y no importa ningún adaptador. Solo usa la biblioteca estándar y numpy.
- **`application`** dice qué pasa y en qué orden. Habla con el exterior por los protocolos de `ports.py`.
- **`adapters`** implementa esos puertos.
- **`cli.py`** es el único que conoce los adaptadores concretos.

## Dónde está cada cosa

```text
src/piano_video/
  domain/        settings, visualizer, narration, notes, hands, timeline, alignment, overlay, thumbnail, output, errors
  application/   render, thumbnail, check, ports
  adapters/      toml_config, midi, score, ffmpeg, fluidsynth, midivisualizer, virtualgl, ass, fonts, container, process
  arguments.py, cli.py
launcher/        el comando instalado con uv
config/          valores por defecto del canal
assets/          fondo por defecto
pieces/          una carpeta por pieza
docker/          parche de MIDIVisualizer para los cuadros por tubería
tools/           herramientas de desarrollo (medir `smart`)
tests/           pruebas con pytest
```

## Índice

| Documento | Contenido |
| --- | --- |
| [Flujos](flujos.md) | El render paso a paso y los relojes del video |
| [Módulos](modulos.md) | Qué hace cada módulo y cada prueba |
| [Librerías y programas](librerias.md) | Qué viene de fuera |
| [Observaciones](observaciones.md) | Límites y cosas frágiles conocidas |

Los comandos y las claves de configuración están en [Configuración](../configuracion.md).
