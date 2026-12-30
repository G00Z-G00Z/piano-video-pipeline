# Contrato HTTP (propuesta)

Todas las rutas, salvo `/health`, piden `Authorization: Bearer <token>`.

| Método y ruta | Entrada | Respuesta |
| --- | --- | --- |
| `GET /health` | | `200 {"status": "ok"}` |
| `POST /v1/renders` | `multipart/form-data`: `piece` (ZIP); opcional `preview_at` (segundos) | `202 {"id": "...", "status": "queued"}` |
| `GET /v1/renders/{id}` | | `200` con el trabajo |
| `GET /v1/renders/{id}/output` | | `200` MP4 o PNG; `409` si no ha terminado |
| `DELETE /v1/renders/{id}` | | `204`; `409` si está corriendo |

El ZIP lleva `piece.toml` en su raíz. Como la carpeta no viaja con su nombre, el pedido acepta `name` (solo letras, números, `-` y `_`) para nombrar la salida.

Trabajo:

```json
{
  "id": "01J...",
  "status": "succeeded",
  "created_at": "2026-12-30T18:00:00Z",
  "warnings": ["..."],
  "error": null,
  "result": {"file": "arabesque.mp4", "duration": 66.75,
             "title": "Arabesque", "composer": "Friedrich Burgmüller", "pianist": "..."}
}
```

Errores: `{"error": "mensaje"}` con `400` (ZIP o nombre inválido), `401`, `404`, `413` (muy grande) y `422` (la pieza no pasa la validación).
