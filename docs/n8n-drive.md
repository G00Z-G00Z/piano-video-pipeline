# Integración con n8n y Google Drive

[← Documentación](README.md)

Esto viene **después** de las dos [fases](plan.md#fases). La descarga desde Drive y la subida a YouTube ya no son parte de este repo: viven en [piano-video-scripts](https://github.com/G00Z-G00Z/piano-video-scripts), y n8n usará esos scripts o el [futuro servicio de render](../specs/003-servicio-de-render/spec.md).

**Estado: diseño. Los workflows todavía no existen.** Cuando existan, su exportación en JSON se guardará en este repo, sin credenciales ni identificadores.

## Carpeta de entrada

Una carpeta `Para publicar` dentro de mis grabaciones. Separarla evita procesar borradores: solo entra lo que yo muevo ahí. Los scripts de hoy (`fetch`) usan una carpeta de grabaciones con una subcarpeta por pieza.

## Workflows previstos

1. **Nueva grabación:** Google Drive Trigger sobre `Para publicar`. Manda un correo pidiendo comentarios y sigue aunque no responda.
2. **Guion:** envía el guion por correo y espera aprobación o cambios (Gmail, operación *Send and Wait for Response*).
3. **Render:** llama al servicio de render, espera el `.mp4` y lo manda a revisión.
4. **Publicación:** al aprobar, sube el video con el nodo de YouTube.

## Secretos

Con n8n, las credenciales de Google viven en n8n. Sin n8n, son archivos locales de piano-video-scripts que git ignora.

## Cosas a cuidar

### Tokens de Google

Si la app OAuth es externa y está en modo *Testing*, el refresh token [caduca a los 7 días](https://developers.google.com/identity/protocols/oauth2#expiration). Hay que pasarla a *In production* y reconectar la credencial.

### YouTube

Se revisa antes de subir. Los límites de la API están en [subir videos](https://github.com/G00Z-G00Z/piano-video-scripts/blob/main/docs/youtube.md#límites-de-google).

### Instagram (fase posterior)

Publicar Reels por API requiere cuenta profesional y que el video esté en una URL pública; un link de Drive no sirve.
