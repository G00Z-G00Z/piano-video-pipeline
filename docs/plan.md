# Plan

[← Documentación](README.md)

## Objetivo

Un portafolio de las piezas que toco que además demuestre que puedo automatizar un canal de YouTube.

- **Para quién:** pianistas y gente que no sabe de piano. Al principio, mi familia.
- **Idioma:** español con subtítulos en inglés.
- **Repertorio:** principalmente clásico.
- **Ritmo:** un video por pieza terminada; idealmente al menos uno al mes.
- **Mi parte:** elegir, tocar, comentar mi práctica y revisar.
- **Parte de Claude:** investigación, guiones, diapositivas, miniaturas, descripciones, calendario, código y edición.

## Requisitos

Lo más importante es generar el video y subirlo. Automatizar viene después.

### Fase 1: desde el repo

- [ ] Tomo la grabación de una carpeta local o la descargo de Drive
- [ ] El video muestra notas cayendo, con el texto de contexto
- [ ] Texto en español, subtítulos en inglés
- [ ] Recibo un guion (contexto histórico, importancia, cómo estudiarla) y lo apruebo
- [ ] Reviso el video y, al aprobarlo, lo subo a YouTube desde el repo
- [ ] Todo corre en Docker
- [ ] Todo es configurable, para que otras personas lo usen con sus carpetas y cuentas
- [ ] El repo explica el pipeline y mi setup

### Fase 2: automatización con n8n y Drive

- [ ] Subo una grabación a Drive y el sistema la detecta solo
- [ ] El sistema me pide comentarios por correo y sigue aunque no agregue nada
- [ ] Apruebo guion y video por correo, y se sube solo
- [ ] Cero edición manual y poca fricción entre grabar y publicar

## Decisiones propuestas

- **Partitura:** no se dibuja en el video. Se usa una partitura MusicXML de licencia libre para saber qué mano toca cada nota; sin ella no se separan las manos, salvo que se pida por altura ([`style.hands.split`](configuracion.md#separación-de-manos)).
- **Audio:** el video puede usar el audio grabado (alineado automáticamente con el MIDI) o sintetizar el MIDI con un soundfont. El Arabesque usa la grabación, porque el soundfont libre suena pobre.
- **Orquestación:** en la fase 1 todo se corre desde el repo; en la fase 2, n8n mueve el flujo (Drive, correo, subida).
- **Render:** en Docker. En la fase 1 corre en mi computadora; en la fase 2, como servicio aparte que n8n llama (propuesta: Railway; Lambda como opción).
- **Revisiones:** en la fase 1, sobre los archivos que genera el repo; en la fase 2, por correo.
- **Configuración:** carpetas, cuentas, canal, idiomas y estilo en archivos de configuración; las credenciales fuera del repo.
- **Repo público:** sin credenciales ni datos privados, y solo partituras y soundfonts con licencia que permita compartirlos.
- **Derechos:** empezar con obras de dominio público.

## Fases

### Fase 1: desde el repo

- [ ] **1.0 Preparación:** README y `docs/`, estructura configurable con Docker, revisar qué trae el MIDI (canales, manos, pedal) y conseguir el MusicXML del Arabesque
- [ ] **1.1 Prueba de concepto:** un video del Arabesque hecho por script. Meta: 2027-01-08
- [ ] **1.2 Guion y texto:** investigación, plantilla en pantalla, subtítulos en inglés, miniatura y descripción
- [ ] **1.3 Subida a YouTube** desde el repo, primero como privado
- [ ] **1.4 Descarga desde Drive**

### Fase 2: automatización

- [ ] **2.0 n8n + Drive:** detección, comentarios, las dos revisiones por correo y subida

### Después

- [ ] Las demás piezas que ya sé
- [ ] Reels de Instagram (vertical 9:16)
- [ ] Extras: mis manos, yo a cámara, videos de conceptos, practice vlogs

## Riesgos

- Si la grabación se aleja mucho de la partitura, el emparejamiento de manos no está probado.
- YouTube bloquea como privados los videos subidos por API desde proyectos sin auditar, y eso afecta al paso 1.3. Ver [n8n y Drive](n8n-drive.md#youtube).
