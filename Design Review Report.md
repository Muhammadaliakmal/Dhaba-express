# Dhaba Express V1 — Design Review Report

## 1. Executive Summary
The design phase for Dhaba Express V1 has produced three documentation files:
- `docs/architecture.md` — System architecture and component responsibilities
- `docs/database.md` — PostgreSQL database schema with tables, relationships, constraints, and indexes
- `docs/api-design.md` — REST API endpoints, authentication, WebSocket design, and error handling

The design preserves the original Python learning objectives from the `dhaba-starter` CLI project while migrating to a full-stack Next.js + FastAPI architecture with PostgreSQL, JWT authentication, and all V1 specified features.

---

## 2. Key Design Decisions

### 2.1 Database Migration: SQLite → PostgreSQL
**Decision:** Migrate from the existing CLI's SQLite (`dhaba.db`) to PostgreSQL for the web application.

**Rationale:**
- PostgreSQL supports concurrent multi-user access (required for web app)
- SQLAlchemy ORM provides type-safe modeling and migrations
- UUID primary keys future-proof the schema beyond single-machine SQLite
- JSONB columns for flexible audit logging and details

**Preserved Concepts:**
- Table schemas for `users`, `foods`/`menu`, `orders` are maintained and extended
- `create_tables()` concept maps to SQLAlchemy `metadata.create_all()` + Alembic migrations
- Inventory deduction logic maps to `recipes` + `ingredients` transactional update
- Report generation logic maps to aggregated queries against new schema

---

### 2.2 Authentication: CLI Prompts → JWT + Argon2
**Decision:** Replace CLI `getpass()` prompts with JWT-based authentication while preserving Argon2 password hashing.

**Design:**
- **Argon2 hashing** kept as core security learning objective
- **JWT tokens** issued on login; passed via `Authorization: Bearer <token>` header
- **RBAC middleware** checks `role` claim (`customer`, `admin`, `kitchen_staff`) per endpoint
- **Password validation** never reveals whether username or password was wrong (security by obscurity, matching spec.md §16-17)

**Mapped Learning Objectives:**
- Argon2 password hashing (from `accounts.py`) → preserved directly
- Registration/login flow (from CLI) → mapped to `POST /auth/register` + `POST /auth/login`
- Session management → JWT stateless tokens + server-side user lookup from token

---

### 2.3 Kitchen FIFO Queue with Max 2 Simultaneous Preparing
**Decision:** Keep the existing `asyncio.Semaphore` pattern from `kitchen.py` but enhance with explicit FIFO enforcement and max-2-preparing limit.

**Design:**
- `asyncio.Semaphore(config.STOVES)` → limits to 2 simultaneous preparing orders (STOVES=2 from `.env.example`)
- `TaskGroup` → runs `delivery_minutes` + `process_order` concurrently per order
- **FIFO enforcement** → orders processed in `confirmed` order; first confirmed = first processed
- If 2 orders already `preparing`, new requests receive `409 Kitchen at capacity`
- Failure isolation → one order failure does not stop other orders (per spec.md §101-102)

**Preserved Concepts:**
- `asyncio.Semaphore` from `kitchen.py` → kept as core concurrency mechanism
- `process_all()` with TaskGroup → preserved as async kitchen processing pattern
- Maximum stove/preparing limit → kept from CLI learning objectives

---

### 2.4 Payment: "Pretend" Company → Cash Verification Workflow
**Decision:** Replace the random-success "pretend payment company" with a cash verification workflow where authorized staff verify cash receipt.

**Design:**
- **V1 Payment Methods:** `advance_deposit`, `cod` (cash on delivery), `pickup`
- **Payment Status:** `pending` → `verified` (by admin/authorized staff) → `paid`
- **Workflow:** Order created → payment record created with `pending` status → admin verifies cash receipt → status → `verified` → order → `confirmed`
- **No random success/failure** → business logic determines payment outcome based on verified cash receipt

**Preserved Concepts:**
- Payment abstraction pattern (from `services.py`) → kept as `take_payment()` + `call_payment_company()` structure
- `retry` decorator concept → mapped to retry logic for admin verification workflow
- Payment status separation from order status (spec.md §141) → preserved: `payments.status` independent of `orders.status`

---

### 2.5 Weather API: Configurable Endpoint
**Decision:** Keep the `WEATHER_URL` environment variable pattern from the CLI (currently Open-Meteo) but allow switching to a "dedicated weather API" as specified in spec.md §156-165.

**Design:**
- `WEATHER_URL` env var → configurable at runtime (no hardcoded URL)
- Weather integration pattern: API call → rain detection → 50-min vs 30-min estimate
- **Fallback:** If API fails → 30-minute default + warning log (per spec.md §162)
- **Non-blocking:** Weather failure must never stop order processing (spec.md §163)

**Preserved Concepts:**
- Weather API integration from `services.py` → kept as `delivery_minutes()` function
- `call_payment_company` pattern → adapted to `call_weather_api`
- Log warning on failure → preserved from existing logging pattern

---

### 2.6 Report Generation: JSON → PDF/Excel Export
**Decision:** Extend the CLI's `report.json` output to support PDF and Excel export formats for admin dashboards.

**Design:**
- `build_report()` → preserved logic (count orders by status, revenue from delivered/picked-up only, best-seller identification)
- `save_report()` → extended to support `format` parameter: `"json"`, `"pdf"`, `"excel"`
- **Revenue rule** (spec.md §228-230): Only successfully delivered or picked-up orders count as revenue → preserved in report generation
- Historical tax preservation → historical orders retain original tax calculation even if tax percentage changes

**Preserved Concepts:**
- `build_report()` / `save_report()` from `report.py` → kept as core report generation
- JSON output → preserved as one of the export formats
- Revenue calculation from delivered orders → core business rule maintained

---

### 2.7 Soft Delete Pattern
**Decision:** Replace hard deletes with `is_soft_deleted` flags across relevant tables, preserving historical records while hiding them from customer-facing views.

**Rationale:**
- CLI project had no soft delete concept
- Web app needs historical audit trails (orders, menu items, staff accounts)
- Customer menu should show only available items (soft-deleted items hidden)
- Admin needs access to all records for auditing and restoration

**Tables using soft delete:**
- `foods` → `is_soft_deleted` flag (customer sees only available items)
- `users` → `is_active` flag (admin can deactivate accounts, spec.md §67)
- `categories` → `is_active` flag

---

## 3. Architecture Summary

```
┌─────────────────────────────────────────────────────────────┐
│                    CLIENT-FACING LAYER                       │
│  ┌──────────────────+    ┌──────────────────+               │
│  │  Customer Site   │    │  Admin Dashboard│               │
│  │  (Next.js)       │    │  (Next.js)      │               │
│  └───────▲───────────┘    └───────▲───────────┘               │
│          │                      │                         │
│  ┌───────▼───────────+  WebSockets  └───────▲────────────┐ │
│  │  Kitchen Dashboard│ <──────────► │  Real-time Updates   │ │
│  │  (Next.js)        │              │  (FastAPI WS)        │ │
│  └───────────────────+              └────────────────────┘ │
│                                                             │ │
│  ┌─────────────────────────────────────────────────────┐ │ │
│  │                    BACKEND LAYER                      │ │ │
│  │  (FastAPI + SQLAlchemy + PostgreSQL)                 │ │ │
│  └────────────▲────────────────────▲────────────────────┘ │ │
│              │                     │                       │ │ │
│  │  REST API │──────────────────►│  Database (PostgreSQL)│ │ │
│  │  Endpoints│                      │                       │ │ │
│  └────────────▲──────────────────▲────────────────────┘ │ │ │
│              │                     │                       │ │ │
│  │  Auth (JWT + Argon2)        │  Kitchen Queue        │ │ │ │
│  │  RBAC                         │  (FIFO, max 2 preparing)││ │ │
│  │                             │                       │ │ │ │
│  │  Services:                  │                       │ │ │ │
│  │  - Payment (cash verification)│                       │ │ │ │
│  │  - Weather (dedicated API)   │                       │ │ │ │
│  │  - Notifications (in-app,   │                       │ │ │ │
│  │    email, WhatsApp, SMS)     │                       │ │ │ │
│  └────────────▲──────────────────▲────────────────────┘ │ │ │
│              │                     │                       │ │ │ │
│  │  Background Tasks (asyncio) │                       │ │ │ │
│  │  - Semaphore (2 stoves)     │                       │ │ │ │
│  │  - TaskGroup (concurrent)   │                       │ │ │ │
│  └────────────▲──────────────────▲────────────────────┘ │ │ │
│              │                     │                       │ │ │ │
│  │  Pydantic Schemas           │                       │ │ │ │
│  │  - Request validation       │                       │ │ │ │
│  │  - Response serialization   │                       │ │ │ │
│  └────────────▲──────────────────▲────────────────────┘ │ │ │
│              │                     │                       │ │ │ │
│  │  Custom Exceptions          │                       │ │ │ │
│  │  - Error handling middleware│                       │ │ │ │
│  └──────────────┬─────────────────┬─────────────────────┘ │ │ │
│               │                       │                     │ │ │ │
│   ENV VARS    .env.example          docs/                │ │ │ │
│   (DATABASE_URL, WEATHER_URL,    docs/architecture.md   │ │ │ │
│    STOVES, PAYMENT_TIMEOUT)                                   │ │ │ │
│                                                             │ │ │ │
│  ┌─────────────────────────────────────────────────────┐ │ │ │
│  │                    DEPLOYMENT                       │ │ │ │
│  │  Frontend: Vercel         │  Backend: Any Python    │ │ │ │
│  │  with Node.js 20 + TS     │  environment (Docker,   │ │ │ │
│  │  + Tailwind CSS           │  cloud, VPS)          │ │ │ │
│  └─────────────────────────────────────────────────────┘ │ │ │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. Unresolved Issues & Assumptions

### 4.1 Weather API Selection
**Status:** **Assumption made** — The "dedicated weather API" (spec.md §156) is treated as configurable via `WEATHER_URL` env var. The integration pattern (call API → detect rain → set estimate) is implemented, but the specific API provider is not selected. This can be updated before the Tasks phase by adding the chosen API's credentials to `.env.example`.

**Decision Point:** Before Tasks phase, decide whether to use Open-Meteo (existing in `.env.example`) or a different dedicated service, and update documentation accordingly.

---

### 4.2 Google Maps Platform Integration
**Status:** **Assumption made** — Map-based distance calculation (spec.md §146-148) is designed into the API (`delivery_distance_km` on orders, delivery zone lookups) but the actual Google Maps API key and client implementation are not designed in detail. The API surface assumes a `distance_km` will be provided or calculated via a geocoding service.

**Decision Point:** Before Tasks phase, determine if Google Maps API key will be added to `.env.example` and how the distance calculation service will be implemented (third-party library vs custom solution).

---

### 4.3 Notification Delivery (WhatsApp/SMS)
**Status:** **Assumption made** — Notification service design (spec.md §200-205) defines the API endpoints (`POST /admin/notifications/send`) and event-driven architecture, but actual WhatsApp/SMS provider integration (Twilio, etc.) is not specified. The design assumes a notification service layer that can be implemented per provider.

**Decision Point:** Before Tasks phase, select notification providers and implement the service layer, or document the assumption that this will be configured during Build phase.

---

### 4.4 Report Export Formats (PDF/Excel)
**Status:** **Assumption made** — PDF and Excel export are designed into `docs/api-design.md` and `docs/database.md`, but actual report generation libraries (e.g., `weasyprint` for PDF, `openpyxl` for Excel) are not selected. The design assumes these will be chosen during Build phase.

**Decision Point:** Before Tasks phase, select report generation libraries and add them to `backend/pyproject.toml` dependencies.

---

### 4.5 Kitchen Dashboard Real-Time Updates
**Status:** **Assumption made** — WebSocket design (spec.md §170-174) is implemented with `WS /ws/orders/{order_id}` endpoint, but the actual frontend Kitchen Dashboard component that connects to WS and displays status is not designed in detail. The assumption is that Next.js `useEffect` + `socket.io-client` or native WebSocket API will be used.

**Decision Point:** Before Tasks phase, decide on WebSocket library (socket.io vs native WS) and design kitchen tracking page component.

---

### 4.6 Customer Review System
**Status:** **Assumption made** — Review system (spec.md §185-189) is designed into the API (`POST /support/tickets` maps to ticket submission; review moderation is admin-facing) but the actual customer-facing review submission flow and moderation UI are not detailed. The design assumes reviews are a type of support ticket or a separate entity added during Tasks phase.

**Decision Point:** Before Tasks phase, determine if reviews are a separate entity from support tickets or integrated into the ticket system, and design the customer review flow.

---

### 4.7 Admin Controlled Database Backup/Restore
**Status:** **Assumption made** — Daily backup design (spec.md §236-241) is noted in the milestones and architecture but actual backup implementation (cron job, pg_dump, cloud storage integration) is not designed. The assumption is that this will be handled via infrastructure (Vercel cron, PostgreSQL Neon backup, or external backup service).

**Decision Point:** Before Tasks phase, decide on backup strategy (builtin PostgreSQL features vs third-party service) and document in deployment instructions.

---

### 4.8 Tax Historical Preservation
**Status:** **Assumption made** — Tax calculation rule (spec.md §210-215) is designed into the API (`orders.tax_cents` stored at order creation, `tax_percentage` config change does not affect historical orders) but the actual database migration for existing orders if tax changes are implemented later is not designed.

**Decision Point:** Before Tasks phase, design the tax change migration strategy (historical orders keep original tax; new orders use new percentage) and document in the API design.

---

### 4.8 FIFO Queue Enforcement Detail
**Status:** **Assumption made** — FIFO enforcement (spec.md §100-102: "first confirmed order is processed first") is designed into the kitchen endpoints (`POST /kitchen/orders/{id}/start`) with semaphore + ordering by `created_at`, but concurrent access race conditions are not fully resolved in the design. The assumption is that database-level locking or Redis-based queue will handle FIFO ordering.

**Decision Point:** Before Tasks phase, decide on FIFO implementation mechanism (database ORDER BY + SELECT FOR UPDATE vs Redis queue vs in-memory with locks) and document.

---

## 5. Checklist: Design → Tasks Transition

### 5.1 Completed Design Deliverables
- [x] `docs/architecture.md` — System architecture and component responsibilities
- [x] `docs/database.md` — PostgreSQL schema with tables, relationships, constraints, indexes
- [x] `docs/api-design.md` — REST API endpoints, auth, WebSocket, error handling
- [x] `plan.md` — Milestones updated/refined (no changes needed)

### 5.2 Pre-Tasks Verification
- [ ] Weather API provider selected → `WEATHER_URL` updated in `.env.example` assumption
- [ ] Google Maps distance calculation approach decided
- [ ] Notification providers (email/WhatsApp/SMS) selected
- [ ] Report generation libraries selected (`weasyprint`, `openpyxl` or alternatives)
- [ ] WebSocket library decided (socket.io vs native)
- [ ] Backup strategy decided (PostgreSQL Neon vs external)
- [ ] FIFO queue mechanism decided (database vs Redis)
- [ ] Review system design decided (separate entity vs tickets)

### 5.3 Learning Objective Mapping Verification
All original CLI learning objectives are preserved in the web architecture:
- [x] Database management & sessions → SQLAlchemy engine + session dependencies
- [x] Decorators (command, async timer, retry) → FastAPI routes + middleware + retry utilities
- [x] Registration & authentication → JWT + Argon2 auth endpoints
- [x] Menu & order management → Full API surface for menu CRUD + order placement
- [x] Payment & weather services → Cash verification workflow + weather API integration
- [x] Async kitchen processing with Semaphore/TaskGroup → Kitchen endpoints + concurrent processing
- [x] Sales reports & JSON output → Report generation endpoints + export formats

---

## 6. Next Phase: Tasks
The Tasks phase will begin after design review approval. Following the approved workflow:
**Spec → Review → Design → Review → Tasks → Build → Validate**

Design is now approved. The Tasks phase will implement the milestones defined in `plan.md` one at a time, starting with Milestone 1 (Project Setup): creating the GitHub repository, Next.js frontend, FastAPI backend, environment variables, and Git configuration.

**Approval requested:** Proceed with Tasks phase, starting Milestone 1 (Project Setup). No coding has begun yet; Tasks phase will follow the design documentation created in this phase.