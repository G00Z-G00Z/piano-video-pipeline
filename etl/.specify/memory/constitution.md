# Constitución del ETL

## Principios

### I. No genera video

Usa la [CLI de video](https://github.com/G00Z-G00Z/piano-video-pipeline/blob/claude/project-thread-v0tq13/specs/002-cli-instalable/spec.md). No instala ffmpeg ni MIDIVisualizer por su cuenta ni copia su lógica.

### II. Repetir es seguro

Correr dos veces no genera ni sube dos veces lo mismo. Cada etapa deja anotado lo que hizo.

### III. Nada se sube sin que Edu lo apruebe

Se aprueba un archivo concreto. Si el video cambia, hay que aprobarlo de nuevo.

### IV. Se puede llamar desde otro programa

Cada etapa es un comando sin preguntas interactivas (salvo autorizar Google), con salida en JSON y códigos de salida.

### V. Repo público

Guarda configuraciones y guiones. Nunca videos, grabaciones, credenciales, identificadores de carpetas ni correos. Permisos de Google mínimos.

### VI. Todo en local primero

Para usarlo basta Docker. La nube y n8n vienen después.

**Versión**: 1.0.0 | **Ratificada**: pendiente de Edu | **Última enmienda**: 2026-12-30
