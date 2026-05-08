# 🗺️ Ianderstanding Roadmap (Multi-Phase)

**Status**: Fase 1 (MVP Core) en marcha. Notion: https://www.notion.so/Iaderstanding-34bdf2c66d9780d4b9fee591dcbd7d34

---

## Fase 0: Fundamentos ✅ COMPLETO

Infraestructura base + OAuth + DB + conectores.

| ID | Feature | Status | Owner | Sprint |
|----|---------|--------|-------|--------|
| F0-001 | Docker Compose local + hot reload | ✅ | — | Sprint 0 |
| F0-002 | PostgreSQL 16 + Alembic migrations | ✅ | — | Sprint 0 |
| F0-003 | FastAPI health endpoint + logging | ✅ | — | Sprint 0 |
| F0-004 | OAuth 2.0 Google Workspace flow | ✅ | — | Sprint 0 |
| F0-005 | Token encryption (Fernet) + auto-refresh | ✅ | — | Sprint 0 |
| F0-006 | Projects CRUD (name, keywords, participants) | ✅ | — | Sprint 0 |
| F0-007 | Gmail connector (metadata-only) | ✅ | — | Sprint 0 |
| F0-008 | Calendar connector | ✅ | — | Sprint 0 |
| F0-009 | Drive connector (file listing) | ✅ | — | Sprint 0 |

---

## Fase 1: MVP Core 🔄 EN MARCHA

Core features: Digest, Brief, Dashboard, Auth hardening, Caching, Audit logs.

<!-- Updated 2026-05-08: Digest + Dashboard confirmed working e2e in browser. Brief code complete, not e2e tested. LLMProvider abstraction added for easy provider/model swap during prototyping. -->

### Features Grandes

#### 1. F1-001: Daily Digest ✅ FUNCIONANDO E2E
Resumen de emails + eventos del día, sintetizado por LLM. **Verificado en browser.**

**Subtasks**:
- `F1-001.1` — ✅ Digest service (Gmail + Calendar aggregation)
- `F1-001.2` — ✅ LLMProvider routing (Anthropic/Gemini intercambiable)
- `F1-001.3` — ✅ Sonnet synthesis (static prompt)
- `F1-001.4` — ✅ GET /api/digest + /api/digest/today endpoints
- `F1-001.5` — ✅ Dashboard component mostrando digest real
- `F1-001.6` — ⏳ Tests para digest service

**Acceptance**: Digest en <3s, clasificación correcta, cero email bodies en DB. — ⚠️ Tests pendientes.

---

#### 2. F1-002: Prompt Caching ⏳ PENDIENTE
System prompts estáticos con cache control → 80%+ hit rate.

**Subtasks**:
- `F1-002.1` — Move system prompts a static constants en prompts/{module}.py
- `F1-002.2` — Add cache_control: {"type": "ephemeral"} en cada Sonnet call
- `F1-002.3` — Metrics: measure cache_creation_input_tokens vs cache_read_input_tokens
- `F1-002.4` — Tests para cache invalidation

**Acceptance**: Cache hit >80%, tokens reducidos >30%.

---

#### 3. F1-003: Pre-Meeting Brief 🟡 CÓDIGO COMPLETO, SIN TEST E2E
Contexto 5min antes de reunión: emails relevantes + docs + decisions.

**Subtasks**:
- `F1-003.1` — ✅ Brief service (event context from Calendar + Gmail + Drive)
- `F1-003.2` — ✅ GET /api/brief/{event_id} endpoint
- `F1-003.3` — ✅ Dashboard "Prepare for meeting" button
- `F1-003.4` — ⏳ Test e2e con event_id real de Calendar
- `F1-003.5` — ⏳ Tests unitarios para brief service

**Acceptance**: Brief en <2s, emails + docs relevantes. — ⚠️ Sin verificación e2e aún.

---

#### 4. F1-004: Dashboard Web ✅ FUNCIONANDO E2E
Next.js 14 UI: login con Google, dashboard con digest. **Verificado en browser.**

**Subtasks**:
- `F1-004.1` — ✅ Auth pages (Google OAuth login + logout)
- `F1-004.2` — ✅ Digest view con datos reales del LLM
- `F1-004.3` — ⏳ Projects list view
- `F1-004.4` — ⏳ Brief view desde evento de Calendar
- `F1-004.5` — ⏳ Mobile responsive CSS

**Acceptance**: Carga <2s, JWT auth, OAuth flow working. — ✅ Auth + Digest OK.

---

#### 5. F1-005: Audit Logs ⏳ PENDIENTE
La tabla `audit_logs` existe en DB pero los servicios aún no escriben en ella.

**Subtasks**:
- `F1-005.1` — ✅ AuditLog model en DB (tabla existe, migración aplicada)
- `F1-005.2` — ⏳ Digest/Brief services escriben audit entries tras cada llamada LLM
- `F1-005.3` — ⏳ GET /api/logs endpoint (admin only)
- `F1-005.4` — ⏳ Logs view en dashboard (admin)
- `F1-005.5` — ⏳ Tests para audit trail

**Acceptance**: Cada request logged, queryable por user/endpoint/date, no secrets.

---

#### 6. F1-006: Auth Hardening ✅ IMPLEMENTADO
Tokens cifrados, auto-refresh, zero plaintext.

**Subtasks**:
- `F1-006.1` — ✅ Fernet encryption para tokens
- `F1-006.2` — ✅ Auto-refresh si <5min to expiry
- `F1-006.3` — ✅ Token lifecycle tests
- `F1-006.4` — ✅ Zero tokens en logs

**Acceptance**: Tokens Fernet-encrypted, auto-refresh, cero exposure. ✅

---

#### 7. F1-007: LLMProvider Abstraction ✅ IMPLEMENTADO
Capa para intercambiar provider (Anthropic/Gemini) y modelo sin tocar lógica de negocio.

`LLM_PROVIDER=anthropic|google` en `.env` selecciona el provider. Provider instanciado en lifespan de FastAPI (`app.state.llm`). Durante prototipado permite comparar Claude vs Gemini sin refactors.

**Subtasks**:
- `F1-007.1` — ✅ `LLMProvider` base class + implementaciones Anthropic y Google
- `F1-007.2` — ✅ `get_llm` FastAPI dependency
- `F1-007.3` — ✅ `.env` vars: GEMINI_API_KEY, GEMINI_SYNTHESIS_MODEL, GEMINI_ROUTING_MODEL

**Acceptance**: Cambio de provider solo requiere cambiar `.env`. ✅

---

## Fase 2: MVP Entrega 📋 PENDIENTE

Reportes + bot + admin panel + E2E tests.

| ID | Feature | Effort | Owner | Notes |
|----|---------|--------|-------|-------|
| F2-001 | Portfolio Reports | M | — | Agregado de proyectos + docs |
| F2-002 | Telegram Bot | M | — | Digests vía Telegram |
| F2-003 | Admin Panel | M | — | User management + audit |
| F2-004 | E2E Tests (Playwright) | M | — | Full flow testing |
| F2-005 | Email Export (PDF) | S | — | Digests → PDF report |
| F2-006 | Multi-language | L | — | i18n para UI + prompts |

---

## Fase 3: V1 Producción 📋 BACKLOG

Cloud deployment + CI/CD + multi-tenant + GDPR.

| ID | Feature | Effort | Notes |
|----|---------|--------|-------|
| F3-001 | Cloud deployment (Heroku/GCP) | L | Prod database + CDN |
| F3-002 | CI/CD pipeline (GitHub Actions) | M | Auto-test + deploy |
| F3-003 | Multi-tenant architecture | L | User isolation + billing |
| F3-004 | GDPR compliance | M | Data deletion + consent |
| F3-005 | Observability (DataDog/New Relic) | M | Metrics + logs + tracing |
| F3-006 | Rate limiting + quotas | S | Per-user API limits |

---

## Fase 4: V2 Escala 📋 BACKLOG

SaaS + analytics + integraciones externas.

| ID | Feature | Effort | Notes |
|----|---------|--------|-------|
| F4-001 | SaaS subscription model | L | Billing + payment |
| F4-002 | Analytics dashboard | M | Usage metrics + insights |
| F4-003 | External integrations | L | Slack, Teams, Outlook |
| F4-004 | Custom prompt builder | M | User-defined prompts |
| F4-005 | Real-time collaboration | L | Shared briefings + comments |

---

## Sprint Planning

### Sprint 1 (Current) — Fase 1 Core
**Goal**: Digest + Brief + Dashboard working end-to-end.

<!-- Updated 2026-05-08 -->
- [x] F1-001: Daily Digest — ✅ e2e verified in browser
- [x] F1-004: Dashboard Web — ✅ login + digest e2e in browser
- [x] F1-006: Auth Hardening — ✅ tokens encrypted, auto-refresh
- [x] F1-007: LLMProvider Abstraction — ✅ Anthropic/Gemini swap via .env
- [~] F1-003: Pre-Meeting Brief — 🟡 code complete, no e2e test yet
- [ ] F1-002: Prompt Caching — ⏳ pending
- [ ] F1-005: Audit Logs — ⏳ table exists, services don't write yet

**Expected completion**: 2026-05-12

### Sprint 2 — Fase 1 Completion
**Goal**: Caching + Audit + Polish.

- [ ] F1-002: Prompt Caching
- [ ] F1-005: Audit Logs
- [ ] Performance tuning
- [ ] Documentation updates
- [ ] Security audit

**Expected completion**: 2026-05-19

### Sprint 3+ — Fase 2+
Portfolio reports, Telegram bot, E2E tests.

---

## Dependency Graph

```
Fase 0 ✅
  ├─ Docker + DB
  ├─ OAuth flow
  ├─ Google connectors
  └─→ Ready for Fase 1

Fase 1 🔄
  ├─ F1-001 Digest
  │   ├─ Haiku routing
  │   └─ Sonnet synthesis
  ├─ F1-003 Brief
  │   ├─ F1-001 (shares services)
  │   └─ Drive context
  ├─ F1-004 Dashboard
  │   ├─ F1-001 + F1-003 (shows output)
  │   └─ Auth (JWT)
  ├─ F1-006 Auth Hardening
  │   └─ Token encryption
  ├─ F1-002 Prompt Caching
  │   └─ F1-001 + F1-003 (improves)
  └─ F1-005 Audit Logs
      └─ Middleware (all endpoints)

Fase 2 📋
  ├─ F2-001 Portfolio Reports
  │   └─ F1-001 (digest service)
  ├─ F2-002 Telegram Bot
  │   └─ F1-001 (digest service)
  ├─ F2-003 Admin Panel
  │   └─ F1-005 (audit logs)
  ├─ F2-004 E2E Tests
  │   └─ F1-001 + F1-003 + F1-004 (test all)
  └─ F2-005 PDF Export
      └─ F1-001 (digest export)

Fase 3 📋
  └─ Cloud + CI/CD + Multi-tenant

Fase 4 📋
  └─ SaaS + Analytics
```

---

## Risk Register

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|-----------|
| Google API rate limits (250 emails/day) | Medium | High | Implement queue + backoff |
| Prompt cache misses (first request overhead) | Low | Low | Monitor cache hit rate |
| OAuth scope rejection (corp domains) | Low | High | Docs + IT contact process |
| LLM hallucination in briefs | Medium | Medium | Validate against source data |
| Database performance (large email history) | Low | High | Pagination + indexing |

---

## Success Metrics (by Fase)

### Fase 1 ✓
- [ ] Digest latency <3s
- [ ] Brief latency <2s
- [ ] Dashboard load <2s
- [ ] Cache hit >80% (F1-002)
- [ ] Zero secrets in logs (F1-006)
- [ ] All tests passing

### Fase 2 ✓
- [ ] Portfolio report generation <5s
- [ ] E2E test coverage >80%
- [ ] Admin panel usable
- [ ] <1% error rate across APIs

### Fase 3 ✓
- [ ] Cloud deploy successful
- [ ] CI/CD auto-tests passing
- [ ] Multi-tenant isolation verified
- [ ] GDPR compliance audit passed

### Fase 4 ✓
- [ ] >50 paying users
- [ ] <2% monthly churn
- [ ] Analytics dashboard live
- [ ] External integrations working
