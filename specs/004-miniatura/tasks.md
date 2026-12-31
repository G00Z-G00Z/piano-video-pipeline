# Tareas: miniatura automática

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Miniatura con el video

- [x] T001 [US1] `domain/thumbnail`: momento con más notas y tamaño del texto, con pruebas (FR-001, FR-004)
- [x] T002 [US1] Portada en ASS y JPG de 1280×720 con ffmpeg (FR-003, FR-004)
- [x] T003 [US1] Caso de uso compartido; `render` escribe `<pieza>.jpg` (FR-001)

## Comando

- [x] T004 [US2] `thumbnail PIEZA` en la imagen: argumentos, sin exigir el audio, códigos de salida (FR-002)
- [x] T005 [US2] `thumbnail` en el comando instalado: montajes y ayuda (FR-002)
- [x] T006 [US2] `thumbnail` en `--json` (FR-005)

## Versión, CI y documentación

- [x] T007 Versión 0.4.0
- [x] T008 El CI y la publicación comprueban el JPG; el CI compara `render` con `thumbnail`
- [x] T009 Constitución (I), contrato de la CLI y documentación

## Sin verificar

Se probó con un MIDI generado desde la partitura, no con una grabación real, y corriendo el código montado sobre la imagen 0.3.0, no sobre una imagen 0.4.0 construida (eso lo hace el CI). Falta ver la miniatura en un teléfono (SC-002) y con `--gpu`.
