# Subir a YouTube

[← README](../README.md)

`piano-etl publish` sube a tu canal un video que ya generaste y revisaste. No genera nada ni publica solo: por defecto el video queda **privado** y tú lo cambias a público en YouTube Studio.

Necesitas configurar una vez un proyecto de Google Cloud (gratis) y dar permiso a tu canal. Los nombres de los menús de Google pueden cambiar.

## 1. Proyecto de Google Cloud (una vez)

1. Entra a [Google Cloud Console](https://console.cloud.google.com/) y crea un proyecto.
2. Activa [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) en ese proyecto.
3. En [Google Auth Platform](https://console.cloud.google.com/auth/overview) llena *Branding* (nombre de la app y correo de contacto) y elige la audiencia **External**.
4. En *Audience*, publica la app (**In production**). En *Testing*, el permiso [caduca a los 7 días](https://developers.google.com/identity/protocols/oauth2#expiration) y habría que autorizar cada semana.
5. En *Clients*, crea un cliente OAuth de tipo **Desktop app** y descarga su JSON.
6. Guárdalo como `secrets/client_secret.json` dentro del repo.

`secrets/` no va en git ni en la imagen de Docker. No compartas su contenido.

## 2. Autorizar tu canal (una vez)

```bash
docker compose build etl
docker compose run --rm --service-ports etl auth
```

Abre en tu navegador la dirección que imprime, elige la cuenta **y el canal** donde quieres subir y acepta. Como la app es tuya y no está verificada, Google muestra una advertencia: entra en *Advanced* y continúa. El permiso queda en `secrets/youtube-token.json`; solo sirve para subir (alcance `youtube.upload`), no para leer, editar ni borrar.

No olvides `--service-ports`: sin él, el navegador no puede devolver la respuesta. Si el comando corre en un servidor, abre antes un túnel desde tu computadora con `ssh -L 8085:localhost:8085 usuario@servidor`.

## 3. Ver qué se va a subir

```bash
docker compose run --rm etl publish pieces/example --video output/example/example.mp4 --dry-run
```

Imprime título, descripción, etiquetas y privacidad, y qué archivo se subiría (avisa si todavía no existe). No se conecta a Google ni necesita credenciales.

## 4. Subir

Primero genera el video (este proyecto no lo genera), míralo y cópialo dentro de `output/`. Después:

```bash
docker compose run --rm etl publish pieces/example --video output/example/example.mp4
```

Sube el archivo de `--video` e imprime el enlace. Revisa el video en [YouTube Studio](https://studio.youtube.com/) y, si te gusta, cámbialo ahí a público.

| Opción | Para qué |
| --- | --- |
| `--video ARCHIVO` | El archivo a subir; obligatorio (dentro del contenedor, por ejemplo en `output/`) |
| `--output CARPETA` | Carpeta del registro de subidas, en lugar de `output/<pieza>` |
| `--privacy private\|unlisted\|public` | En lugar de `privacy` |
| `--again` | Subir aunque ese mismo archivo ya se haya subido |
| `--secrets CARPETA` | Carpeta de credenciales dentro del contenedor |

Cada subida se anota en `output/<pieza>/youtube.json`. Con eso el mismo archivo no se sube dos veces; si generas de nuevo el video, se sube como un video **nuevo** y te avisa del anterior.

## Configurar título, descripción y miniatura

El título y el compositor salen de la tabla `[piece]` del `piece.toml` de la pieza:

```toml
[piece]
title = "Gymnopédie No. 1"
composer = "Erik Satie"
```

Lo demás va en [`config/etl.toml`](../config/etl.toml) (todos los videos) o en el `publish.toml` de la carpeta de la pieza (solo esa pieza). Las claves van sin tabla:

```toml
description = """
{title}, de {composer}.
Grabación casera."""
thumbnail = "miniatura.jpg"   # junto al publish.toml
```

| Clave | Qué es | Por defecto |
| --- | --- | --- |
| `privacy` | `private`, `unlisted` o `public` | `private` |
| `title` | Hasta 100 caracteres | `{title} — {composer}` |
| `description` | Hasta 5000 bytes | ver `config/etl.toml` |
| `tags` | Lista; hasta 500 caracteres en total | piano, compositor, título… |
| `category` | Número de categoría de YouTube | `"10"` (Música) |
| `made_for_kids` | Si el video es para niños (YouTube obliga a declararlo) | `false` |
| `notify_subscribers` | Avisar a suscriptores | `true` |
| `thumbnail` | jpg o png de hasta 2 MB, relativa al archivo que la nombra | ninguna |
| `language` | Idioma del título y la descripción | `es` |

- En título, descripción y etiquetas se puede usar `{title}`, `{composer}` y `{pianist}`. `{pianist}` sale de la clave `pianist` de `config/etl.toml`, vacía por defecto. Sin pianista se quitan las líneas y etiquetas que lo mencionan.
- Ni el título ni la descripción pueden llevar `<` o `>`. `publish --dry-run` revisa todo esto.
- Las miniaturas propias requieren [verificar el canal con un teléfono](https://www.youtube.com/verify). Si falla, el video se sube igual y el programa avisa.

## Límites de Google

- Desde el 2 de noviembre de 2026, los videos subidos por API desde proyectos sin auditar [ya no quedan bloqueados como privados](https://developers.google.com/youtube/v3/revision_history). Algunas páginas de ayuda pueden decir todavía lo contrario; la primera subida real lo confirma. Si YouTube aplica otra privacidad que la pedida, el programa avisa.
- La cuota por defecto es de 100 subidas al día por proyecto.

## Problemas

| Mensaje | Qué hacer |
| --- | --- |
| `falta secrets/youtube-token.json` o `el permiso caducó` | Repite el [paso 2](#2-autorizar-tu-canal-una-vez). Si caduca cada semana, la app sigue en *Testing* |
| `youtubeSignupRequired` | Autorizaste una cuenta sin canal; repite el paso 2 y elige el canal |
| `accessNotConfigured` | Falta activar YouTube Data API v3 |
| `quotaExceeded`, `uploadLimitExceeded` | Espera al día siguiente |
| `falló la conexión … revisa YouTube Studio` | Antes de repetir, comprueba que el video no haya llegado |
| `este archivo ya se subió` | Usa el enlace que muestra, o `--again` |

Sin Docker: `uv run piano-etl auth` y `uv run piano-etl publish pieces/<pieza> --video <archivo>`.
