# Especificación: CLI instalable

**Carpeta**: `specs/002-cli-instalable` | **Creada**: 2026-12-30 | **Estado**: pendiente, no hay código

**Origen**: Edu: el generador de video "puede ser una CLI instalable"; luego se verá si hace falta una API; primero todo en local.

## Escenarios de usuario

### Historia 1: usarlo desde otro proyecto (P1)

[piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts), que vive en otro repo, genera videos sin copiar el código ni las dependencias de este.

**Prueba independiente**: desde una carpeta fuera del repo, un comando genera el video de una pieza y devuelve su resultado en JSON.

1. **Dado** que ya construí este repo, **cuando** otro proyecto usa su imagen como base, **entonces** tiene el comando `piano-video` con todo lo que necesita.
2. **Dado** `render --json`, **entonces** la última salida es un JSON con la ruta del video y los datos de la pieza.
3. **Dado** una configuración de canal propia (`--config`), **entonces** la usa en lugar de la de ejemplo.

### Historia 2: tenerlo como comando en mi computadora (P2)

Instalo `piano-video` una vez y lo uso en cualquier carpeta, sin clonar el repo ni escribir `docker compose`.

1. **Dado** el comando instalado y Docker, **cuando** corro `piano-video render ./mi-vals --output ./videos`, **entonces** obtengo el video en `./videos`.
2. **Dado** que Docker no está corriendo o falta la imagen, **entonces** el error dice qué hacer.

## Requisitos funcionales

- **FR-001**: DEBE ofrecer los mismos subcomandos y opciones que la [línea de comandos actual](../001-cli-de-video/spec.md).
- **FR-002**: La imagen de Docker DEBE tener nombre y versión, y poder usarse como base de otro proyecto.
- **FR-003**: DEBE aceptar la carpeta de la pieza, la de salida y el archivo de configuración en cualquier ruta.
- **FR-004**: El comando de la computadora DEBE necesitar solo Docker además de sí mismo; MIDIVisualizer, ffmpeg y FluidSynth no se instalan en el equipo.
- **FR-005**: DEBE poder dibujar con GPU con la misma opción de hoy.
- **FR-006**: `--version` DEBE decir la versión.

## Criterios de éxito

- **SC-001**: Instalarlo en un equipo con Docker son dos comandos como máximo.
- **SC-002**: piano-video-scripts genera un video sin tener ninguna dependencia de video propia.

## Decidido

- **S-1** (2026-12-30): "instalable" significa un comando que por dentro usa Docker, no instalar MIDIVisualizer y ffmpeg en el equipo.

## Supuestos (por confirmar)

- **S-2**: Al principio la imagen se construye en local; publicarla en el registro de GitHub (ghcr.io) se decide después.
