# Ianderstanding — Executive Project Assistant (MVP Local)

Asistente ejecutivo que agrega contexto de Google Workspace (Gmail, Calendar, Drive) para generar digests diarios, briefings pre-reunión y vistas de portfolio. MVP local sobre Docker Compose.

---

## Requisitos previos

- Docker Desktop ≥ 4.x
- Python 3.12+ (solo si quieres correr el backend fuera de Docker)
- Node.js 20+ (solo si quieres correr el frontend fuera de Docker)
- Cuenta Google con acceso a Gmail, Calendar y Drive
- Proyecto en Google Cloud Console con OAuth 2.0 configurado
- API key de Anthropic

---

## Configuración inicial (una sola vez)

### 1. Clonar y preparar variables de entorno

```bash
cp .env.example .env
```

Edita `.env` y rellena:

| Variable | Cómo obtenerla |
|---|---|
| `SECRET_KEY` | `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `GOOGLE_CLIENT_ID` | Google Cloud Console → APIs & Services → Credentials |
| `GOOGLE_CLIENT_SECRET` | Mismo lugar |
| `ANTHROPIC_API_KEY` | console.anthropic.com |
| `GEMINI_API_KEY` | Google AI Studio — solo si quieres probar `LLM_PROVIDER=google` |

Las variables de PostgreSQL ya tienen valores por defecto funcionales para desarrollo local.

### Configurar proveedor LLM

Backend usa **Claude Sonnet 4.6** (síntesis) + **Claude Haiku 4.5** (routing) vía Anthropic API por defecto:

```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

Para otros proveedores, ver [docs/llm-provider.md](docs/llm-provider.md).

`GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET` son obligatorias para OAuth Workspace: conectar Gmail, Calendar y Drive del usuario. Si necesitas cambiar proveedor LLM, configura la variable `LLM_PROVIDER` y las credenciales correspondientes.

### 2. Configurar Google Cloud Console

1. Crea un proyecto en [console.cloud.google.com](https://console.cloud.google.com)
2. Habilita estas APIs:
   - Gmail API
   - Google Calendar API
   - Google Drive API
3. Crea credenciales OAuth 2.0 (tipo **Web application**)
4. Añade URI de redirección autorizado: `http://localhost:8000/api/auth/google/callback`
5. Descarga el Client ID y Client Secret → pégalos en `.env`

> **Nota:** Si usas una cuenta de Google Workspace corporativa, los scopes `gmail.readonly`, `calendar.events` y `drive.readonly` pueden requerir aprobación del administrador de dominio (1–2 días hábiles).

---

## Arrancar el stack

```bash
docker compose up --build
```

Esto levanta tres servicios:

| Servicio | URL | Descripción |
|---|---|---|
| `backend` | http://localhost:8000 | FastAPI (hot reload activo) |
| `frontend` | http://localhost:3000 | Next.js 14 |
| `db` | localhost:5432 | PostgreSQL 16 |

El backend espera a que PostgreSQL esté healthy antes de arrancar.

### Aplicar migraciones (primera vez)

Con el stack corriendo, en otra terminal:

```bash
docker compose exec backend alembic upgrade head
```

Esto crea las tablas: `users`, `oauth_tokens`, `projects`, `audit_logs`.

### Verificar que todo funciona

```bash
curl http://localhost:8000/api/health
# → {"status": "ok", "db": "connected", "version": "0.1.0"}
```

---

## Autenticación con Google

El flujo OAuth completo:

1. Abre http://localhost:8000/api/auth/google en el navegador
2. Autoriza la aplicación en la pantalla de consentimiento de Google
3. Google redirige a `/api/auth/google/callback` con un `code`
4. El backend intercambia el code por tokens, los cifra con Fernet y los guarda en DB
5. Recibe un JWT en la respuesta → úsalo como `Bearer token` en todas las peticiones

```bash
# Ejemplo con el token recibido
export TOKEN="eyJ..."

curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/auth/me
# → {"id": "...", "email": "tu@email.com", "name": "Tu Nombre", "is_admin": false}
```

---

## Endpoints disponibles

Resumen rápido — ver [docs/guia_api.md](docs/guia_api.md) para referencia completa con parámetros, responses y errores.

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| GET | `/api/health` | ❌ | Estado del servicio y DB |
| GET | `/api/auth/google` | ❌ | Inicia flujo OAuth (redirect a Google) |
| GET | `/api/auth/google/callback` | ❌ | Callback OAuth, devuelve JWT |
| GET | `/api/auth/me` | ✅ JWT | Perfil del usuario autenticado |
| POST | `/api/auth/logout` | ✅ JWT | Cierra sesión y revoca token Google |
| POST | `/api/projects` | ✅ JWT | Crear proyecto |
| GET | `/api/projects` | ✅ JWT | Listar proyectos activos |
| GET | `/api/projects/{id}` | ✅ JWT | Detalle de proyecto |
| PUT | `/api/projects/{id}` | ✅ JWT | Actualizar proyecto |
| DELETE | `/api/projects/{id}` | ✅ JWT | Desactivar proyecto (soft delete) |
| GET | `/api/digest/today` | ✅ JWT + Google OAuth | Digest diario con Gmail + Calendar |
| GET | `/api/digest` | ✅ JWT + Google OAuth | Alias de digest/today |
| GET | `/api/brief/{event_id}` | ✅ JWT + Google OAuth | Briefing pre-reunión |

Documentación interactiva completa: http://localhost:8000/api/docs

Documentación técnica de referencia:

- [API — Guía completa](docs/guia_api.md) — endpoints, parámetros, responses, errores, middlewares
- [DB — Guía completa](docs/guia_sql.md) — tablas, columnas, relaciones, diagrama ERD, operaciones
- [LLM Provider Guide](docs/llm-provider.md) — cambio entre Anthropic y Gemini

---

## Gestión de proyectos (taxonomía)

Los proyectos son la base del sistema de clasificación. Cada proyecto necesita al menos 2 keywords que permitan al agente router asociar emails y eventos al proyecto correcto.

```bash
curl -X POST http://localhost:8000/api/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Proyecto Acme",
    "keywords": ["acme", "contrato acme", "Rodriguez Acme"],
    "participants": ["juan@acme.com", "maria@acme.com"],
    "labels": ["cliente", "prioridad-alta"]
  }'
```

Configura entre 5 y 8 proyectos activos para que el clasificador funcione bien.

---

## Desarrollo local (sin Docker)

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Necesitas una DB PostgreSQL corriendo (puedes usar solo el servicio db de Docker)
docker compose up db -d

alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Tests

```bash
cd backend
pytest                              # todos los tests
pytest tests/test_health.py -v     # un archivo concreto
```

---

## Estructura del proyecto

```
├── backend/
│   ├── app/
│   │   ├── api/routes/           # Endpoints: auth, health, projects
│   │   ├── core/                 # config.py, security.py, dependencies.py
│   │   ├── db/                   # models.py, session.py, base.py
│   │   ├── integrations/         # gmail.py, calendar.py
│   │   ├── prompts/              # System prompts por módulo (Fase 1+)
│   │   ├── services/             # Lógica de agentes (Fase 1+)
│   │   └── main.py
│   ├── alembic/                  # Migraciones de DB
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   └── app/                      # Next.js App Router
├── docker-compose.yml
├── .env.example
└── .gitignore
```

---

## Comandos útiles

```bash
# Ver logs de un servicio
docker compose logs -f backend

# Acceder a la DB directamente
docker compose exec db psql -U ianderstanding -d ianderstanding_db

# Verificar tokens cifrados (deben ser bytes, no texto plano)
docker compose exec db psql -U ianderstanding -d ianderstanding_db -c "SELECT user_id, expires_at, scopes FROM oauth_tokens;"

# Crear nueva migración (requiere DB activa)
docker compose exec backend alembic revision -m "descripcion"
docker compose exec backend alembic upgrade head

# Parar y limpiar volúmenes (borra la DB)
docker compose down -v

# Rebuild de un servicio concreto
docker compose up --build backend
```

---

## Seguridad — comportamientos críticos

- **Tokens OAuth** se cifran con Fernet antes de guardarse en DB. Nunca aparecen en logs ni se pasan a Claude.
- **Cuerpos de email** nunca se almacenan. Solo metadata: `from`, `subject`, `date`, `id`, `snippet` (≤200 chars).
- **Documentos de Drive** solo se leen en contexto de sesión; nunca se persisten.
- **Calendar** — cualquier escritura requiere confirmación explícita del usuario (no implementado en Fase 0).

---

## Roadmap

| Fase | Estado | Contenido |
|---|---|---|
| Fase 0 — Fundamentos | ✅ Completo | Docker, OAuth, DB, proyectos, conectores Gmail/Calendar |
| Fase 1 — MVP Core | 🔄 En marcha | ✅ F1-001 Digest, ✅ F1-003 Brief, ✅ F1-004 Dashboard web, ✅ F1-006 Auth hardening — Pendiente: F1-002 Prompt caching, F1-005 Audit logs |
| Fase 2 — MVP Entrega | Pendiente | Portfolio, Reporting, Telegram bot, panel admin, E2E tests |
| Fase 3 — V1 Producción | Backlog | Cloud, CI/CD, multi-tenant, observabilidad, RGPD |
| Fase 4 — V2 Escala | Backlog | SaaS, integraciones externas, analytics |

Roadmap completo en Notion: https://www.notion.so/Iaderstanding-34bdf2c66d9780d4b9fee591dcbd7d34
