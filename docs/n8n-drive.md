# Integración con n8n y Google Drive

[← Documentación](README.md)

Esto es la **fase 2**. En la [fase 1](plan.md#fases) todo se corre desde el repo, incluida la descarga desde Drive y la subida a YouTube.

**Estado: diseño. Los workflows todavía no existen.** Cuando existan, su exportación en JSON se guardará en este repo, sin credenciales ni identificadores.

## Carpeta de entrada

Una carpeta `Para publicar` dentro de mis grabaciones. Separarla evita procesar borradores: solo entra lo que yo muevo ahí.

## Workflows previstos

1. **Nueva grabación:** Google Drive Trigger sobre `Para publicar`. Manda un correo pidiendo comentarios y sigue aunque no responda.
2. **Guion:** envía el guion por correo y espera aprobación o cambios (Gmail, operación *Send and Wait for Response*).
3. **Render:** llama al servicio de render, espera el `.mp4` y lo manda a revisión.
4. **Publicación:** al aprobar, sube el video con el nodo de YouTube.

## Secretos

En la fase 2 las credenciales de Google viven en n8n. En la fase 1 serán archivos locales que git ignora. Los identificadores van en `.env` (ver [`.env.example`](../.env.example)), que git ignora.

## Cosas a cuidar

### Tokens de Google

Si la app OAuth es externa y está en modo *Testing*, el refresh token [caduca a los 7 días](https://developers.google.com/identity/protocols/oauth2#expiration). Hay que pasarla a *In production* y reconectar la credencial.

### YouTube

Los videos subidos con `videos.insert` desde proyectos de API sin auditar quedan [restringidos a privado](https://developers.google.com/youtube/v3/docs/videos/insert), y [según la ayuda de YouTube](https://support.google.com/youtube/answer/7300965) no se pueden cambiar a públicos a mano: hay que volver a subirlos. Para publicar automáticamente hay que pasar antes la [auditoría de cumplimiento](https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits). Mientras tanto, la alternativa es subir el video aprobado desde YouTube Studio.

### Instagram (fase posterior)

Publicar Reels por API requiere cuenta profesional y que el video esté en una URL pública; un link de Drive no sirve.
