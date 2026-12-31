# Especificación: servicio de render

**Carpeta**: `specs/003-servicio-de-render` | **Creada**: 2026-12-30 | **Estado**: aplazado por Edu; nada implementado. La [CLI instalable](../002-cli-instalable/spec.md) ya existe; se retoma si hace falta una API

**Origen**: pedido de Edu ("CLI y servicio para generar videos") y lo que falta según [Docker y nube](../../docs/docker.md#llevarlo-a-la-nube).

## Escenarios de usuario

### Historia 1: pedir un video por HTTP (P1)

Otro programa (n8n, o piano-video-scripts en la nube) manda la carpeta de una pieza, espera y descarga el MP4.

**Prueba independiente**: con el servicio levantado, tres llamadas con `curl` (crear, consultar, descargar) entregan el mismo video que la línea de comandos.

1. **Dado** un ZIP válido de una pieza, **cuando** lo envío, **entonces** recibo de inmediato un identificador de trabajo.
2. **Dado** un trabajo terminado, **cuando** lo consulto, **entonces** veo estado, avisos y datos del resultado, y puedo descargar el video.
3. **Dado** un trabajo que falla, **entonces** veo el mismo mensaje de error que daría la línea de comandos.

### Historia 2: errores al momento (P2)

1. **Dado** un `piece.toml` inválido o un archivo que falta, **cuando** envío la pieza, **entonces** responde con error sin crear trabajo.

### Historia 3: ver un cuadro (P3)

1. **Dado** una pieza y un segundo, **cuando** pido un preview, **entonces** el trabajo entrega un PNG.

### Casos límite

- Dos pedidos a la vez: el segundo espera en cola.
- El servicio se reinicia a medio render: ese trabajo queda como fallido y se puede volver a pedir.
- ZIP demasiado grande, con rutas que salen de la carpeta o con enlaces simbólicos: se rechaza.
- `piece.toml` que apunta a archivos fuera de su carpeta: se rechaza.
- Sin espacio en disco: el trabajo falla con ese motivo.

## Requisitos funcionales

- **FR-001**: DEBE aceptar la [carpeta de una pieza](../001-cli-de-video/contracts/carpeta-de-pieza.md) como ZIP, según [el contrato HTTP](contracts/api.md).
- **FR-002**: DEBE usar el mismo caso de uso, validaciones y configuración del canal que la línea de comandos.
- **FR-003**: DEBE procesar los trabajos en segundo plano, uno a la vez por defecto, y conservar su estado al reiniciar.
- **FR-004**: DEBE exigir un token en toda llamada salvo `/health`, y no arrancar sin token configurado.
- **FR-005**: DEBE impedir que una pieza recibida lea o escriba fuera de su carpeta de trabajo (rutas absolutas, `..`, enlaces, opciones de MIDIVisualizer que apuntan a archivos, `audio.soundfont`).
- **FR-006**: DEBE limitar el tamaño de subida y borrar los trabajos pasado un plazo configurable.
- **FR-007**: DEBE correr con la misma imagen de Docker y configurarse con variables de entorno.
- **FR-008**: NO DEBE guardar credenciales de Google ni saber de dónde vino la pieza.

## Entidades

- **Trabajo**: identificador, tipo (video o cuadro), estado (`queued`, `running`, `succeeded`, `failed`), fechas, avisos, error.
- **Resultado**: archivo, duración, título, compositor, pianista.

## Criterios de éxito

- **SC-001**: El video del servicio es equivalente al de la línea de comandos con la misma pieza y configuración.
- **SC-002**: Crear un trabajo responde en menos de 5 s con una pieza de 100 MB en red local.
- **SC-003**: Levantarlo es un solo `docker compose up`.

## Supuestos (por confirmar)

- **S-1**: n8n y piano-video-scripts lo llaman por **HTTP**, no ejecutando comandos.
- **S-2**: La pieza viaja dentro del pedido y el video se descarga; no hay carpeta compartida. Así funciona igual en local y en la nube.
- **S-3**: Un solo usuario de confianza. No hay cuentas, cuotas ni varias máquinas.
- **S-4**: Primero corre en la computadora de Edu; la nube (Railway) se decide después de medir ahí.
