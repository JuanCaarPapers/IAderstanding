# Guía de la Base de Datos

> Generado automáticamente desde schema ORM y migraciones Alembic. Actualiza este archivo cuando modifiques el schema.
> Última actualización: 2026-05-08

## Instrucciones para agentes de IA

> Lee esta sección antes de cualquier operación sobre la base de datos.

- **No modifiques ninguna tabla que no aparezca en este documento.** Si necesitas una estructura que no está aquí, detente y pide confirmación humana.
- **Antes de cualquier INSERT / UPDATE / DELETE**, verifica las FK de la tabla objetivo y el comportamiento de sus dependientes.
- **`oauth_tokens`**: los campos `access_token_enc` y `refresh_token_enc` son bytes cifrados con Fernet. **Nunca** leas ni escribas tokens en texto plano.
- **Soft delete en `projects`**: usa `is_active = false`, nunca `DELETE` directo.
- **Audit logs**: solo para lectura. No insertes manualmente — los servicios lo hacen vía ORM.
- **Ante cualquier duda marcada con `⚠️ Verificar`**, no procedas — escala al humano.
- **Migraciones**: nunca escribas o ejecutes una migración sin revisión humana.
- **En producción**: cualquier UPDATE sin WHERE, DELETE sin WHERE, o ALTER TABLE requiere aprobación explícita.

---

## Información general

- **Motor de BD**: PostgreSQL 16
- **ORM**: SQLAlchemy (async) con Alembic para migraciones
- **Nombre de la BD**: `ianderstanding_db`
- **Usuario**: `ianderstanding`
- **Convenciones de nombres**: `snake_case` en tablas y columnas
- **IDs**: UUID v4 generados por la aplicación (`uuid.uuid4()`)
- **Soft delete**: Solo en `projects` (campo `is_active`)
- **Timestamps**: `created_at` en todas las tablas; `updated_at` en `oauth_tokens` y `projects`
- **Migración inicial**: `37e572d46a94_initial_schema.py` (2026-04-24)

---

## Tablas

---

### `users`

**Descripción**: Usuarios registrados vía Google OAuth. Creados automáticamente en el primer login.

| Columna | Tipo | Null | Default | Índice | Descripción |
|---------|------|------|---------|--------|-------------|
| `id` | UUID | NOT NULL | `uuid4()` en app | PK | Identificador único del usuario |
| `email` | VARCHAR(255) | NOT NULL | — | UNIQUE | Email de Google del usuario |
| `name` | VARCHAR(255) | NOT NULL | — | — | Nombre completo (del id_token de Google) |
| `is_admin` | BOOLEAN | NOT NULL | `false` | — | Flag de administrador |
| `created_at` | TIMESTAMP WITH TZ | NOT NULL | `NOW()` | — | Fecha de registro |

**Relaciones**:
- Tiene uno `oauth_tokens` a través de `user_id` (1:1)
- Tiene muchos `projects` a través de `user_id` (1:N)
- Tiene muchos `audit_logs` a través de `user_id` (1:N)

**Notas**:
- Sin soft delete — si se elimina un usuario, se eliminan en cascada sus tokens y logs (⚠️ no hay CASCADE definida en la migración — verificar antes de hacer DELETE)
- `email` es inmutable después del registro (no hay endpoint de actualización)

---

### `oauth_tokens`

**Descripción**: Tokens OAuth de Google cifrados con Fernet. Un token por usuario (1:1 con `users`).

| Columna | Tipo | Null | Default | Índice | Descripción |
|---------|------|------|---------|--------|-------------|
| `id` | UUID | NOT NULL | `uuid4()` en app | PK | Identificador del token |
| `user_id` | UUID | NOT NULL | — | FK → `users.id`, UNIQUE | Propietario del token |
| `access_token_enc` | BYTEA | NOT NULL | — | — | Access token cifrado con Fernet |
| `refresh_token_enc` | BYTEA | NULL | — | — | Refresh token cifrado (puede ser NULL si Google no lo devuelve) |
| `expires_at` | TIMESTAMP WITH TZ | NOT NULL | — | — | Expiración del access token |
| `scopes` | VARCHAR(500) | NOT NULL | — | — | Scopes concedidos (espacio-separados) |
| `updated_at` | TIMESTAMP WITH TZ | NOT NULL | `NOW()` | — | Última actualización (auto-renovación) |

**Relaciones**:
- Pertenece a `users` a través de `user_id`

**Notas**:
- `UNIQUE` en `user_id` garantiza máximo 1 token por usuario
- El campo `updated_at` se actualiza en cada auto-renovación del access token
- Al hacer logout, la fila completa se elimina (`DELETE`) — no hay soft delete aquí
- **NUNCA** leer `access_token_enc` o `refresh_token_enc` directamente: son bytes cifrados con Fernet

---

### `projects`

**Descripción**: Proyectos de clasificación definidos por el usuario. Usados por el agente router para asociar emails y eventos al proyecto correcto.

| Columna | Tipo | Null | Default | Índice | Descripción |
|---------|------|------|---------|--------|-------------|
| `id` | UUID | NOT NULL | `uuid4()` en app | PK | Identificador del proyecto |
| `user_id` | UUID | NOT NULL | — | FK → `users.id` | Propietario del proyecto |
| `name` | VARCHAR(255) | NOT NULL | — | — | Nombre del proyecto |
| `keywords` | JSON | NOT NULL | `[]` | — | Lista de keywords para clasificación |
| `participants` | JSON | NOT NULL | `[]` | — | Lista de emails de participantes |
| `labels` | JSON | NOT NULL | `[]` | — | Etiquetas del proyecto |
| `is_active` | BOOLEAN | NOT NULL | `true` | — | Soft delete flag |
| `created_at` | TIMESTAMP WITH TZ | NOT NULL | `NOW()` | — | Fecha de creación |
| `updated_at` | TIMESTAMP WITH TZ | NOT NULL | `NOW()` | — | Última modificación |

**Relaciones**:
- Pertenece a `users` a través de `user_id`

**Notas**:
- `is_active = false` = soft delete. Los endpoints de lista solo devuelven `is_active = true`
- `keywords` debe tener entre 2 y 10 elementos (validado a nivel API, no en BD)
- Sin índice en `user_id` — si la tabla crece, considerar añadir uno
- No hay índice compuesto `(user_id, is_active)` — ⚠️ Verificar rendimiento si hay muchos proyectos por usuario

---

### `audit_logs`

**Descripción**: Registro de operaciones de los módulos de IA (digest, brief). Captura métricas de uso de tokens y errores. **No contiene cuerpos de email ni documentos.**

| Columna | Tipo | Null | Default | Índice | Descripción |
|---------|------|------|---------|--------|-------------|
| `id` | UUID | NOT NULL | `uuid4()` en app | PK | Identificador del log |
| `user_id` | UUID | NOT NULL | — | FK → `users.id` | Usuario que ejecutó la operación |
| `module` | VARCHAR(50) | NOT NULL | — | — | Módulo: `digest`, `brief`, `report`... |
| `sources` | JSON | NULL | — | — | Metadata de fuentes usadas: `[{type, id, label, url}]` |
| `tokens_input` | INTEGER | NOT NULL | `0` | — | Tokens enviados al LLM |
| `tokens_output` | INTEGER | NOT NULL | `0` | — | Tokens generados por el LLM |
| `tokens_cached` | INTEGER | NOT NULL | `0` | — | Tokens servidos desde caché (prompt caching) |
| `error` | TEXT | NULL | — | — | Mensaje de error si la operación falló |
| `created_at` | TIMESTAMP WITH TZ | NOT NULL | `NOW()` | — | Timestamp de la operación |

**Relaciones**:
- Pertenece a `users` a través de `user_id`

**Notas**:
- Solo lectura desde el exterior — los servicios insertan vía ORM
- `sources` almacena únicamente metadata: `type` (email/calendar/drive), `id`, `label`, `url`. **Nunca cuerpos de email ni contenido de documentos.**
- `error` no nulo indica operación fallida — útil para diagnóstico
- Sin índice en `(user_id, module, created_at)` — ⚠️ Verificar si se implementan reportes de uso

---

## Diagrama de relaciones

```mermaid
erDiagram
  users ||--o| oauth_tokens : "tiene (1:1)"
  users ||--o{ projects : "tiene (1:N)"
  users ||--o{ audit_logs : "tiene (1:N)"

  users {
    uuid id PK
    string email UK
    string name
    boolean is_admin
    timestamp created_at
  }

  oauth_tokens {
    uuid id PK
    uuid user_id FK
    bytes access_token_enc
    bytes refresh_token_enc
    timestamp expires_at
    string scopes
    timestamp updated_at
  }

  projects {
    uuid id PK
    uuid user_id FK
    string name
    json keywords
    json participants
    json labels
    boolean is_active
    timestamp created_at
    timestamp updated_at
  }

  audit_logs {
    uuid id PK
    uuid user_id FK
    string module
    json sources
    int tokens_input
    int tokens_output
    int tokens_cached
    text error
    timestamp created_at
  }
```

---

## Convenciones del proyecto

- **Nombres**: `snake_case` en tablas y columnas
- **IDs**: UUID v4 generados en la aplicación (no `SERIAL`)
- **Timestamps**: siempre `TIMESTAMP WITH TIME ZONE` (timezone-aware)
- **Soft delete**: solo en `projects` vía `is_active = false`
- **Campos de auditoría**: `created_at` en todas las tablas; `updated_at` solo donde hay modificaciones (`oauth_tokens`, `projects`)
- **Cifrado**: tokens OAuth en `BYTEA` cifrados con Fernet — nunca texto plano
- **JSON**: campos de listas (`keywords`, `participants`, `labels`, `sources`) usan tipo JSON nativo de PostgreSQL
- **Multi-tenant**: no hay campo `tenant_id` — aislamiento por `user_id`

---

## Guía de operaciones comunes

### Consultar un usuario y su estado OAuth

```sql
SELECT u.id, u.email, u.name, u.is_admin,
       ot.expires_at, ot.scopes, ot.updated_at
FROM users u
LEFT JOIN oauth_tokens ot ON ot.user_id = u.id
WHERE u.email = 'usuario@ejemplo.com';
```

### Listar proyectos activos de un usuario

```sql
SELECT id, name, keywords, is_active, created_at
FROM projects
WHERE user_id = '<uuid>'
  AND is_active = true
ORDER BY created_at DESC;
```

### Ver uso de tokens por módulo (últimos 7 días)

```sql
SELECT module,
       COUNT(*) AS operaciones,
       SUM(tokens_input) AS total_input,
       SUM(tokens_output) AS total_output,
       SUM(tokens_cached) AS total_cached
FROM audit_logs
WHERE user_id = '<uuid>'
  AND created_at >= NOW() - INTERVAL '7 days'
GROUP BY module;
```

### Ver errores recientes

```sql
SELECT module, error, created_at
FROM audit_logs
WHERE error IS NOT NULL
ORDER BY created_at DESC
LIMIT 20;
```

### Verificar tokens cifrados (deben ser bytes, no texto)

```sql
SELECT user_id, expires_at, scopes, updated_at
FROM oauth_tokens;
-- access_token_enc y refresh_token_enc no deben consultarse directamente
```
