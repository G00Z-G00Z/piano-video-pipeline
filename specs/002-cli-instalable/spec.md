# Especificación: CLI instalable

**Carpeta**: `specs/002-cli-instalable` | **Creada**: 2026-12-30 | **Estado**: implementada; `--gpu` probado con un cuadro en NVIDIA; Intel sin probar

**Origen**: Edu: un comando, "súper simple", que genera **un video por llamada**, totalmente configurable por TOML o por argumentos, con preview, GPU opcional, buen reporte de errores, preferentemente Docker pero instalable con `uv`. **No sube videos.**

El detalle de cada argumento está en el [contrato de la CLI](contracts/cli.md).

## Escenarios de usuario

### Historia 1: instalarlo y usarlo en cualquier carpeta (P1)

1. **Dado** un equipo con Docker y `uv`, **cuando** corro `uv tool install` y `piano-video setup`, **entonces** tengo el comando sin clonar el repo.
2. **Dado** una carpeta de pieza en cualquier ruta, **cuando** corro `piano-video render ./mi-vals`, **entonces** el video queda en `./output/mi-vals/`.
3. **Dado** que Docker no corre o falta la imagen, **entonces** el error dice qué comando correr.

### Historia 2: configurarlo todo sin editar el repo (P1)

1. **Dado** `--config canal.toml`, **entonces** sus valores se aplican sobre los de fábrica y `piece.toml` gana sobre ellos.
2. **Dado** un argumento (`--background`, `--speed`, `--audio`, `--title`, ...), **entonces** gana sobre todos los archivos.
3. **Dado** `--set style.visualizer.show-particles=false`, **entonces** cambia cualquier clave que exista en TOML.
4. **Dado** `preview --at 20` con los mismos argumentos, **entonces** veo ese cuadro como saldrá en el video.

### Historia 3: usarlo desde otro programa (P2)

1. **Dado** `--json`, **entonces** stdout es un solo objeto JSON (éxito o error) y todo lo demás va a stderr.
2. **Dado** cualquier error, **entonces** el código de salida lo distingue y no aparece un traceback (salvo con `--verbose`).

### Historia 4: usar la imagen de Docker como comando (P1)

1. **Dado** solo Docker, **cuando** corro la imagen publicada en Docker Hub montando mi carpeta, **entonces** tengo los mismos subcomandos de generación (`render`, `preview`, `thumbnail`, `validate`, `show`) y sus argumentos, sin clonar ni construir nada; `setup` y `--mount` son solo del comando instalado.

### Historia 5: fijar una versión (P2)

1. **Dado** una etiqueta `vX.Y.Z`, **cuando** instalo el comando desde ella y corro `setup`, **entonces** el comando y la imagen son de la versión `X.Y.Z`.

### Casos límite

- Ruta con espacios o enlaces simbólicos: funciona.
- Archivo nombrado en un TOML fuera de las carpetas montadas: el error lo dice y sugiere `--mount`.
- Interrupción (Ctrl-C): se detiene el contenedor y el video anterior queda intacto.

## Requisitos funcionales

- **FR-001**: DEBE ofrecer `render`, `preview`, `thumbnail`, `validate`, `show` y `setup`, sobre **una** pieza por llamada.
- **FR-002**: DEBE instalarse con `uv tool install` y necesitar solo Docker para generar video.
- **FR-003**: DEBE combinar: valores de fábrica < `--config` < `piece.toml` < argumentos.
- **FR-004**: Todo lo que se puede poner en TOML DEBE poderse poner por argumento. Los argumentos se prefieren a variables de entorno.
- **FR-005**: `piece.toml` DEBE ser opcional si título, compositor y MIDI llegan como argumentos.
- **FR-006**: DEBE aceptar piezas, salida, configuración y archivos en cualquier ruta.
- **FR-007**: DEBE dibujar con GPU con `--gpu nvidia|intel`, sin editar archivos, y fallar si terminara dibujando por software.
- **FR-008**: DEBE terminar con 0 (bien), 1 (falló la generación) o 2 (argumentos, configuración o archivos mal), y decir qué hacer.
- **FR-009**: `--json` DEBE dar ruta, duración, título, compositor, pianista y avisos.
- **FR-010**: NO DEBE subir videos ni guardar credenciales.
- **FR-011**: La imagen DEBE publicarse en Docker Hub desde GitHub Actions, con las etiquetas `<versión>` y `latest` (y `-gpu` para la de GPU), solo si antes la imagen sin GPU genera un video.
- **FR-012**: La imagen publicada DEBE incluir las licencias del código y de MIDIVisualizer.
- **FR-013**: El comando, el paquete de la imagen, la etiqueta de git `vX.Y.Z` y las etiquetas de Docker Hub DEBEN llevar la misma versión.
- **FR-014**: La publicación DEBE hacerse solo desde una etiqueta `v*` de git y fallar si no coincide con la versión del código.

## Criterios de éxito

- **SC-001**: Instalar son dos comandos.
- **SC-002**: Generar un video con la configuración por defecto es un comando con un solo argumento.
- **SC-003**: [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts) genera videos sin tener dependencias de video propias.

## Decidido

- "Instalable" es un comando en Python, sin dependencias, que corre la imagen de Docker.
- La imagen se publica en Docker Hub (2026-12-31). Para `linux/amd64`.
- `setup` descarga de Docker Hub la imagen de su misma versión (`g00zg00z/piano-video`); con `--source` la construye (2026-12-31).
