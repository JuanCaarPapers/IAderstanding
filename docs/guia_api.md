# Guía de la API

> Generado automáticamente desde el código fuente. Actualiza este archivo cuando añadas o modifiques endpoints.
> Última actualización: 2026-05-08

## Instrucciones para agentes de IA

> Lee esta sección antes de cualquier operación sobre la API.

- **No invoques ningún endpoint que no aparezca en este documento.** Si necesitas una operación que no está aquí, detente y pide confirmación humana.
- **Los endpoints marcados con efectos secundarios** (writes a BD, emails, eventos) requieren confirmación explícita antes de ejecutarse en entornos no-sandbox.
- **Los endpoints sin auth (`❌`)** son públicos — no asumas que son seguros para exponer datos sensibles.
- **Ante cualquier duda marcada con `⚠️ Verificar`**, no procedas — escala al humano.
- **En operaciones de escritura (POST, PUT, PATCH, DELETE)**: confirma siempre el entorno (desarrollo / staging / producción) antes de ejecutar.
- **No construyas rutas por inferencia.** Usa solo lo documentado aquí.

---

## Información general

- **Base URL**: `http://localhost:8000` (desarrollo local)
- **Docs interactivos**: http://localhost:8000/api/docs (Swagger) | http://localhost:8000/api/redoc (ReDoc)
- **Formato de respuesta**: JSON
- **Autenticación global**: JWT Bearer — `Authorization: Bearer <token>` — excepto endpoints indicados con `❌`
- **Token JWT**: obtenido tras completar el flujo OAuth Google (`/api/auth/google/callback`)
- **Google OAuth requerido**: endpoints de IA (`/api/digest/*`, `/api/brief/*`) requieren además Google OAuth conectado
- **Versión**: 0.1.0

---

## Índice de endpoints

| Método | Ruta | Auth | Google OAuth | Descripción |
|--------|------|------|--------------|-------------|
| GET | `/api/health` | ❌ | ❌ | Estado del servicio y DB |
| GET | `/api/auth/google` | ❌ | ❌ | Inicia flujo OAuth (redirect) |
| GET | `/api/auth/google/callback` | ❌ | ❌ | Callback OAuth, devuelve JWT |
| GET | `/api/auth/me` | ✅ JWT | ❌ | Perfil del usuario autenticado |
| POST | `/api/auth/logout` | ✅ JWT | ❌ | Cierra sesión y revoca token Google |
| POST | `/api/projects` | ✅ JWT | ❌ | Crear proyecto |
| GET | `/api/projects` | ✅ JWT | ❌ | Listar proyectos activos del usuario |
| GET | `/api/projects/{project_id}` | ✅ JWT | ❌ | Detalle de proyecto |
| PUT | `/api/projects/{project_id}` | ✅ JWT | ❌ | Actualizar proyecto |
| DELETE | `/api/projects/{project_id}` | ✅ JWT | ❌ | Desactivar proyecto (soft delete) |
| GET | `/api/digest/today` | ✅ JWT | ✅ | Digest diario (Gmail + Calendar) |
| GET | `/api/digest` | ✅ JWT | ✅ | Alias de `/api/digest/today` |
| GET | `/api/brief/{event_id}` | ✅ JWT | ✅ | Briefing pre-reunión |

---

## Módulo: Health

### GET /api/health

**Descripción**: Comprueba que el servicio y la base de datos responden.
**Auth requerida**: No
**Archivo**: `backend/app/api/routes/health.py`

**Request body**: N/A

**Response 200**:
```json
{
  "status": "ok",
  "db": "connected",
  "version": "0.1.0"
}
```

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 503 | DB no disponible |

---

## Módulo: Auth

### GET /api/auth/google

**Descripción**: Inicia el flujo OAuth 2.0 con Google. Redirige al usuario a la pantalla de consentimiento de Google.
**Auth requerida**: No
**Archivo**: `backend/app/api/routes/auth.py`

**Scopes solicitados**:
- `openid`
- `userinfo.email`, `userinfo.profile`
- `gmail.readonly`
- `calendar.events`
- `drive.readonly`

**Request body**: N/A

**Response**: Redirect HTTP 302 a `accounts.google.com`

---

### GET /api/auth/google/callback

**Descripción**: Callback OAuth. Google redirige aquí con `code`. El backend intercambia el código por tokens, cifra y guarda en DB, crea/actualiza el usuario, y redirige al frontend con un JWT.
**Auth requerida**: No
**Archivo**: `backend/app/api/routes/auth.py`
**Efectos secundarios**: Escribe/actualiza `users` y `oauth_tokens` en BD.

**Query params**:
| Param | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `code` | string | Sí | Authorization code de Google |

**Response**: Redirect HTTP 302 a `{FRONTEND_URL}/auth/callback?token=<jwt>`

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 400 | Error en intercambio OAuth (code inválido, expirado) |

---

### GET /api/auth/me

**Descripción**: Devuelve el perfil del usuario autenticado.
**Auth requerida**: ✅ JWT
**Archivo**: `backend/app/api/routes/auth.py`

**Request body**: N/A

**Response 200**:
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "name": "Nombre Apellido",
  "is_admin": false
}
```

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 401 | Token ausente, inválido, o usuario no encontrado |

---

### POST /api/auth/logout

**Descripción**: Revoca el token Google en los servidores de Google (best-effort) y elimina el `OAuthToken` de la BD. El JWT sigue válido hasta su expiración natural — el cliente debe eliminarlo.
**Auth requerida**: ✅ JWT
**Archivo**: `backend/app/api/routes/auth.py`
**Efectos secundarios**: Elimina fila de `oauth_tokens`.

**Request body**: N/A

**Response 200**:
```json
{
  "message": "Logged out successfully"
}
```

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 401 | Token JWT inválido |

---

## Módulo: Projects

> Todos los endpoints requieren JWT. El usuario solo accede a sus propios proyectos (filtrado por `user_id`).

### POST /api/projects

**Descripción**: Crea un nuevo proyecto de clasificación. Mínimo 2 keywords requeridas.
**Auth requerida**: ✅ JWT
**Archivo**: `backend/app/api/routes/projects.py`
**Efectos secundarios**: Inserta fila en `projects`.

**Request body**:
```json
{
  "name": "Proyecto Acme",
  "keywords": ["acme", "contrato acme"],
  "participants": ["juan@acme.com"],
  "labels": ["cliente", "prioridad-alta"]
}
```

| Campo | Tipo | Requerido | Validación |
|-------|------|-----------|-----------|
| `name` | string | Sí | 1–255 chars |
| `keywords` | string[] | Sí | 2–10 elementos |
| `participants` | string[] | No | Default `[]` |
| `labels` | string[] | No | Default `[]` |

**Response 201**:
```json
{
  "id": "uuid",
  "name": "Proyecto Acme",
  "keywords": ["acme", "contrato acme"],
  "participants": ["juan@acme.com"],
  "labels": ["cliente", "prioridad-alta"],
  "is_active": true,
  "created_at": "2026-05-08T10:00:00Z",
  "updated_at": "2026-05-08T10:00:00Z"
}
```

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 401 | Token inválido |
| 422 | Validación fallida (name vacío, keywords < 2) |

---

### GET /api/projects

**Descripción**: Lista proyectos activos del usuario autenticado.
**Auth requerida**: ✅ JWT
**Archivo**: `backend/app/api/routes/projects.py`

**Filtros implícitos**: Solo devuelve proyectos con `is_active = true` y `user_id = current_user.id`.

**Request body**: N/A

**Response 200**:
```json
[
  {
    "id": "uuid",
    "name": "Proyecto Acme",
    "keywords": ["acme"],
    "participants": [],
    "labels": [],
    "is_active": true,
    "created_at": "...",
    "updated_at": "..."
  }
]
```

---

### GET /api/projects/{project_id}

**Descripción**: Detalle de un proyecto específico.
**Auth requerida**: ✅ JWT
**Archivo**: `backend/app/api/routes/projects.py`

**Path params**:
| Param | Tipo | Descripción |
|-------|------|-------------|
| `project_id` | UUID | ID del proyecto |

**Response 200**: mismo schema que POST response.

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 401 | Token inválido |
| 404 | Proyecto no encontrado o pertenece a otro usuario |

---

### PUT /api/projects/{project_id}

**Descripción**: Actualiza campos del proyecto. Solo los campos enviados se modifican (PATCH semántico aunque sea PUT).
**Auth requerida**: ✅ JWT
**Archivo**: `backend/app/api/routes/projects.py`
**Efectos secundarios**: Actualiza fila en `projects` (y `updated_at`).

**Path params**:
| Param | Tipo | Descripción |
|-------|------|-------------|
| `project_id` | UUID | ID del proyecto |

**Request body** (todos opcionales):
```json
{
  "name": "Nuevo nombre",
  "keywords": ["keyword1", "keyword2"],
  "participants": ["email@example.com"],
  "labels": ["nueva-etiqueta"]
}
```

**Response 200**: schema completo del proyecto actualizado.

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 401 | Token inválido |
| 404 | Proyecto no encontrado |
| 422 | Validación fallida |

---

### DELETE /api/projects/{project_id}

**Descripción**: Desactiva el proyecto (soft delete — establece `is_active = false`). No elimina la fila.
**Auth requerida**: ✅ JWT
**Archivo**: `backend/app/api/routes/projects.py`
**Efectos secundarios**: Actualiza `is_active = false` en `projects`.

**Path params**:
| Param | Tipo | Descripción |
|-------|------|-------------|
| `project_id` | UUID | ID del proyecto |

**Response**: 204 No Content

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 401 | Token inválido |
| 404 | Proyecto no encontrado |

---

## Módulo: Digest

> Requiere JWT + Google OAuth conectado. Lee Gmail (emails sin leer) y Calendar (eventos de hoy). Síntesis vía LLM.

### GET /api/digest/today

**Descripción**: Genera el digest ejecutivo diario combinando emails sin leer y agenda del día. Síntesis con LLM (Sonnet 4.6).
**Auth requerida**: ✅ JWT + Google OAuth
**Archivo**: `backend/app/api/routes/digest.py`
**Efectos secundarios**: Ninguno (solo lectura de Google APIs + llamada LLM).

**Request body**: N/A

**Response 200**:
```json
{
  "content": "Texto sintetizado por el LLM...",
  "generated_at": "2026-05-08T10:00:00Z",
  "sources": [
    {
      "type": "email",
      "id": "msg_id",
      "label": "Asunto del email",
      "url": "..."
    }
  ]
}
```

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 401 | JWT inválido, Google OAuth no conectado, o token Google revocado |
| 502 | Error en Google APIs o fallo del LLM |

---

### GET /api/digest

**Descripción**: Alias de `/api/digest/today`. Mismo comportamiento y respuesta.
**Archivo**: `backend/app/api/routes/digest.py`

---

## Módulo: Brief

> Requiere JWT + Google OAuth conectado. Lee Calendar + Gmail relacionado con el evento. Síntesis vía LLM.

### GET /api/brief/{event_id}

**Descripción**: Genera el briefing pre-reunión para un evento de Calendar. Combina detalles del evento + emails relacionados + docs de Drive relevantes → síntesis LLM.
**Auth requerida**: ✅ JWT + Google OAuth
**Archivo**: `backend/app/api/routes/brief.py`
**Efectos secundarios**: Ninguno (solo lectura).

**Path params**:
| Param | Tipo | Descripción |
|-------|------|-------------|
| `event_id` | string | ID del evento en Google Calendar |

**Response 200**:
```json
{
  "content": "Briefing sintetizado por el LLM...",
  "generated_at": "2026-05-08T10:00:00Z",
  "event_id": "google_calendar_event_id",
  "event_title": "Reunión con cliente",
  "project_id": "uuid o null",
  "project_name": "Proyecto Acme o null",
  "sources": [
    {
      "type": "calendar",
      "id": "event_id",
      "label": "Reunión con cliente",
      "url": "..."
    }
  ]
}
```

**Posibles errores**:
| Código | Cuándo ocurre |
|--------|---------------|
| 401 | JWT inválido o Google OAuth no conectado |
| 404 | Evento no existe en el calendario del usuario |
| 502 | Error en Google APIs o fallo del LLM |

---

## Apéndice: Middlewares y dependencias

### Autenticación JWT (`get_current_user`)
- Token en header `Authorization: Bearer <token>`
- Decodifica JWT con `SECRET_KEY`, extrae `user_id`, consulta `users` en DB
- Falla con 401 si: token ausente, inválido, o usuario no existe en DB

### Google OAuth (`get_current_oauth_token`)
- Requiere `get_current_user` primero
- Busca `OAuthToken` del usuario en DB
- Auto-renueva el access token si expira en menos de 5 minutos usando el refresh token
- Si el refresh token fue revocado: elimina el token de DB y falla con 401

### LLM Provider (`get_llm`)
- Devuelve instancia de `LLMProvider` creada en el lifespan de la app
- Configurado por `LLM_PROVIDER` en `.env` (`anthropic` o `google`)
- Anthropic: Sonnet 4.6 (síntesis), Haiku 4.5 (routing)
