# Ianderstanding API Reference

Guía para humanos y modelos. Define contrato HTTP, auth, entradas, salidas y errores esperados.

Base local:

```text
http://localhost:8000
```

Docs OpenAPI generadas:

```text
GET /api/docs
GET /api/redoc
```

## Reglas Globales

- JSON siempre, salvo redirects OAuth.
- Endpoints protegidos usan `Authorization: Bearer <jwt>`.
- `jwt` sale de `GET /api/auth/google/callback`.
- OAuth tokens Google nunca aparecen en respuestas, logs ni contexto LLM.
- Email bodies nunca se exponen ni guardan; solo metadata/snippets.
- `Source` nunca contiene body.

```ts
type Source = {
  type: "email" | "event" | "doc" | string;
  id: string;
  label: string;
  url?: string | null;
};
```

## Health

### `GET /api/health`

Auth: no.

Response `200`:

```json
{
  "status": "ok",
  "db": "connected",
  "version": "0.1.0"
}
```

Response `503`:

```json
{
  "status": "error",
  "db": "disconnected",
  "version": "0.1.0"
}
```

## Auth

### `GET /api/auth/google`

Auth: no.

Effect: redirects user to Google OAuth consent.

Response: HTTP redirect to Google.

### `GET /api/auth/google/callback`

Auth: no.

Query:

```ts
{
  code: string;
}
```

Effect:

- Exchanges Google code for tokens.
- Upserts `users`.
- Stores encrypted OAuth tokens in `oauth_tokens`.
- Returns app JWT.

Response `200`:

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

Errors:

- `400`: OAuth exchange failed.

### `GET /api/auth/me`

Auth: Bearer JWT.

Response `200`:

```json
{
  "id": "9b3e9a8a-7b7a-4f58-8a2e-6d8a0b7b8c21",
  "email": "user@example.com",
  "name": "User Name",
  "is_admin": false
}
```

Errors:

- `401`: missing/invalid JWT or user not found.

### `POST /api/auth/logout`

Auth: no server state required.

Response `200`:

```json
{
  "message": "Logged out successfully"
}
```

Client deletes JWT locally.

## Projects

All project endpoints require Bearer JWT.

```ts
type ProjectResponse = {
  id: string;
  name: string;
  keywords: string[];
  participants: string[];
  labels: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
};
```

### `POST /api/projects`

Creates active project for current user.

Body:

```json
{
  "name": "Proyecto Alpha",
  "keywords": ["alpha", "roadmap"],
  "participants": ["pm@example.com"],
  "labels": ["cliente", "alta-prioridad"]
}
```

Validation:

- `name`: required, 1-255 chars.
- `keywords`: required, 2-10 strings.
- `participants`: optional list.
- `labels`: optional list.

Response `201`: `ProjectResponse`.

Errors:

- `401`: auth failed.
- `422`: invalid body.

### `GET /api/projects`

Lists active projects for current user.

Response `200`:

```json
[
  {
    "id": "9b3e9a8a-7b7a-4f58-8a2e-6d8a0b7b8c21",
    "name": "Proyecto Alpha",
    "keywords": ["alpha", "roadmap"],
    "participants": ["pm@example.com"],
    "labels": ["cliente"],
    "is_active": true,
    "created_at": "2026-05-04T10:00:00Z",
    "updated_at": "2026-05-04T10:00:00Z"
  }
]
```

### `GET /api/projects/{project_id}`

Path:

```ts
project_id: string; // UUID
```

Response `200`: `ProjectResponse`.

Errors:

- `404`: project missing or belongs to another user.

### `PUT /api/projects/{project_id}`

Partial update.

Body:

```json
{
  "name": "Proyecto Alpha 2026",
  "keywords": ["alpha", "q2", "roadmap"],
  "participants": ["pm@example.com", "lead@example.com"],
  "labels": ["cliente"]
}
```

All fields optional. Same validation as create when present.

Response `200`: `ProjectResponse`.

Errors:

- `404`: project missing or belongs to another user.
- `422`: invalid body/path.

### `DELETE /api/projects/{project_id}`

Soft delete: sets `is_active=false`.

Response `204`: empty body.

Errors:

- `404`: project missing or belongs to another user.

## Digest

### `GET /api/digest/today`

Primary endpoint for daily digest.

Auth: Bearer JWT + connected Google OAuth.

Inputs:

- Current user from JWT.
- Google OAuth token from DB.
- Gmail unread emails from last 24h, max 50.
- Calendar events for today.

Response `200`:

```json
{
  "content": "## URGENCIAS\nSin urgencias detectadas...",
  "generated_at": "2026-05-04T10:15:30.123456Z",
  "sources": [
    {
      "type": "email",
      "id": "18f...",
      "label": "Alpha deadline"
    },
    {
      "type": "event",
      "id": "calendar-event-id",
      "label": "Alpha Review",
      "url": "https://calendar.google.com/event?eid=..."
    }
  ]
}
```

Behavior:

- Writes `AuditLog` on success and LLM failure.
- Gmail failure tolerated: returns calendar-only digest.
- Calendar failure tolerated: returns email-only digest.
- LLM failure returns `502`.

Errors:

- `401`: JWT missing/invalid or Google account not connected.
- `502`: digest generation/LLM failure.

### `GET /api/digest`

Compatibility alias. Same contract as `/api/digest/today`.

## Meeting Brief

### `GET /api/brief/{event_id}`

Auth: Bearer JWT + connected Google OAuth.

Path:

```ts
event_id: string; // Google Calendar event id
```

Inputs:

- Calendar event by ID.
- Active projects for current user.
- `LLMProvider.classify()` for project routing.
- Gmail search by project/title keywords, last 14 days, max 50.
- Drive doc search by keywords, max 5 docs, metadata only.

Response `200`:

```json
{
  "content": "## RESUMEN EJECUTIVO\n...",
  "generated_at": "2026-05-04T10:20:30.123456Z",
  "event_id": "calendar-event-id",
  "event_title": "Alpha Review",
  "project_id": "9b3e9a8a-7b7a-4f58-8a2e-6d8a0b7b8c21",
  "project_name": "Proyecto Alpha",
  "sources": [
    {
      "type": "event",
      "id": "calendar-event-id",
      "label": "Alpha Review",
      "url": "https://calendar.google.com/event?eid=..."
    },
    {
      "type": "email",
      "id": "18f...",
      "label": "Alpha update"
    },
    {
      "type": "doc",
      "id": "drive-file-id",
      "label": "Alpha Roadmap",
      "url": "https://drive.google.com/file/d/..."
    }
  ]
}
```

Behavior:

- Calendar event missing returns `404`.
- Router failure tolerated: `project_id=null`, `project_name=null`.
- Gmail failure tolerated: brief uses event + docs.
- Drive failure tolerated: brief uses event + emails.
- LLM failure writes audit and returns `502`.
- Audit token counts include routing + synthesis when available.

Errors:

- `401`: JWT missing/invalid or Google account not connected.
- `404`: calendar event not found.
- `502`: brief generation/LLM failure.

## Error Shape

FastAPI errors generally return:

```json
{
  "detail": "Human-readable error"
}
```

Validation errors return FastAPI/Pydantic standard `422` shape:

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "name"],
      "msg": "Field required",
      "input": {}
    }
  ]
}
```

## Smoke Calls

```bash
curl http://localhost:8000/api/health
```

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/auth/me
```

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/digest/today
```

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/brief/$EVENT_ID
```
