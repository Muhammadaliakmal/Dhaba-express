# Dhaba Express V1 final quality audit

26 December 2026 · Local working-tree review

**Historical snapshot — superseded.** This audit records an earlier implementation state. Later changes and current release evidence are tracked in [release-acceptance.md](release-acceptance.md), updated 27 December 2026. Do not use the findings below as current task status.

**Release decision: hold.** The repaired build and SQLite tests provide evidence for core flows. The V1 release still lacks a verified PostgreSQL deployment and several required operator, customer, and recovery workflows.

## Scope and evidence

The web project is the Git repository in `dhaba-express-web`. The approved reference set for this audit was [spec.md](spec.md), [architecture.md](architecture.md), [Database.md](Database.md), [api-design.md](api-design.md), and [tasks.md](tasks.md). The file is capitalized `Database.md` in Git. The local spec labels itself a draft even though the task treats it as approved. The separate parent-level documents and CLI are outside the web repository. The CLI suite was attempted for completeness.

Several approved documents disagree. This audit applies the spec's automatic confirmation before cash collection and the spec's exclusion of soft-deleted items from the customer menu. It retains the architecture's intermediate `cooked` state. The implementation stamps confirmation and puts the accepted order directly in the waiting queue in one transaction. The API's older order-creation and transition examples and the architecture's payment-first flow require reconciliation. The spec and architecture require four notification channels and PDF and Excel; the task list calls for in-app only and permits a JSON fallback. Both interpretations still have release gaps. The cancellation spec permits post-preparation cancellation without ingredient restoration, while the API's narrative and sample conflict on cash refunds. The audit leaves cash refund handling open.

Evidence labels in this report identify source inspection, SQLite behavioral verification, mocked providers, and live local HTTP checks. Each has a different scope. The checks use local test data.

## Verified behavior and repairs

- The initial backend run reproduced all nine reported failures. The first exception was `NoForeignKeysError` on `Food.order_items`. The remaining eight surfaced the failed mapper registry. This affected ORM use on any database and occurred in the SQLite fixture. Missing ORM foreign keys were restored for orders, order items, recipes, and support tickets. UUID and datetime response fields now serialize through typed schemas. PostgreSQL JSONB remains the production audit-log type and SQLite uses a JSON variant. The test suite now creates an isolated in-memory database with foreign keys enabled.
- Registration, duplicate input, valid and invalid login, access enforcement, refresh purpose, customer versus admin permissions, and the auth login throttle were exercised in SQLite. Argon2 uses a worker thread for auth hashing and verification. JWT access and refresh tokens require expiry and subject and use distinct token purposes. Protected requests reload the account and role. Inactive users cannot log in or refresh. A secret is required at configuration load. Staff listing serializes only public fields, and staff deactivation is restricted to kitchen accounts. Previously issued access tokens without a purpose claim require a new login. [RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html#section-3.12)
- Public menu filtering, recipe updates, unavailable versus soft-deleted food, and support create/reply/read ownership were exercised. The customer UI now sends selections and quantities through the shared cart to a server-side checkout quote. Pickup, delivery, and advance cash choices use server totals. Prices are represented in minor units, including customization deltas. The customer can view order history, edit quantity before preparation, cancel, and open tracking.
- SQLite regressions exercised recipe-based portions and extras, low-stock thresholds, insufficient stock rollback, quote changes, tax persistence, modification, and exactly-once cancellation restoration based on captured ingredients. Existing orders without ingredient snapshots return a staff-assistance error for changes that would require reconstructing stock. No historical deductions were inferred.
- An accepted order creates a pending cash record atomically. SQLite tests verified that another customer cannot read the order or payment, and an authenticated customer cannot record receipt. Admin receipt sets Paid and records an audit entry without changing kitchen status. Delivered and picked-up orders alone contribute to revenue. JSON reports produce date-filtered aggregates, best sellers, reservation-derived consumption for completed orders, and cash breakdowns.
- Kitchen FIFO and two-stove limits were exercised sequentially through the API. Kitchen users can start the next waiting order and progress it from preparing to cooked to ready. Admin can dispatch or complete, reject, and cancel through protected routes. PostgreSQL advisory locking and row locks are present in source. Concurrent PostgreSQL behavior remains unverified.
- ASGI WebSocket tests exercised owner validation, rejection of a different customer, initial persisted state, status changes, and reconnect snapshots. The handler reads committed state at two-second intervals and rechecks access. Browser credentials use a WebSocket subprotocol and the origin allowlist is enforced. Query-token compatibility is opt-in. Host/proxy upgrade behavior and WebSocket capacity remain unverified. [OWASP WebSocket Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)
- Mocked Maps responses exercised delivery fees and out-of-range rejection in checkout. Mocked weather responses exercised rain at 50 minutes, clear conditions at 30 minutes, and failure fallback at 30 minutes. The weather service omits exception URLs from its fallback logs. Delivery quoting requires a configured Maps key and restaurant address. Pickup remains available.
- Frontend production compilation, TypeScript, prerendering, and lint were run. Local Next.js returned HTTP 200 for ten application routes, including tracking, admin orders, kitchen, and support. Local FastAPI returned 200 for database readiness, menu categories, and OpenAPI against a separate seeded SQLite database. These checks demonstrate serving and rendering routes on HTTP. Interactive visual and browser workflows remain open.

## Requirements traceability

| Spec section | Result and remaining evidence |
|---|---|
| 1–3 · product, stack, roles | Next.js 16.5, TypeScript, Tailwind, FastAPI, SQLAlchemy, Pydantic, JWT and Argon2 present. Architecture names Next.js 14. PostgreSQL/Neon and external hosting remain unverified. Customer, kitchen and admin entries exist. Customer profile and customer administration are absent. |
| 4 · customer ordering | Registration, menu, cart, portions/extras, checkout quote, payment selection, order placement, history, cancellation and quantity edit wired. Browser modification does not edit customization selections or portion. Customer-facing price and availability are server validated. The cart and checkout have empty, loading and error states. |
| 5 · order lifecycle and kitchen | Valid kitchen and fulfillment operations, reject/cancel and automatic queue entry are implemented. PostgreSQL parallel claims and inventory contention need integration tests. The requested Semaphore, TaskGroup, background processing and failure-isolation flow are absent. The earlier unreachable cooking/delivery simulation was replaced by explicit kitchen/dispatch actions. |
| 6 · inventory | Recipe arithmetic, positive schema inputs, locked stock updates, exact snapshot restoration, and threshold queries exist. Threshold alerts appear as an admin count/API query. Event-driven alerts and operator ingredient/recipe screens remain absent. Pre-audit orders require stock reconciliation before eligible changes or cancellation. |
| 7 · cash | Three methods and pending-to-paid receipt exist, with order ownership and admin audit. The architecture's separate Verified-to-Paid work step and a delegated cash verifier permission are absent. No refund workflow or reconciliation ledger. |
| 8–9 · delivery and weather | Zone list/create/update, provider-derived distance, radius checks and min/per-km fee integrated with checkout. Where zones overlap, the smallest eligible radius is used. Modern/provider-enabled Maps account, production origin configuration, and live provider availability are unverified. Weather estimate is read on tracking with service defaults for coordinates, so destination-specific estimates and a persisted ETA are absent. |
| 10 · live tracking | Authenticated ASGI ownership, persisted snapshots and reconnect behavior verified on SQLite. Browser consumes the socket and retries on disconnect. Runtime transport/reverse proxy and browser expiry/re-authentication remain open. |
| 11 · menu | API has food create/edit, category creation, required options on create, availability and soft delete. Category edit/deactivate and customization edit/delete are missing. Public soft deletes are filtered. Admin menu UI is missing. |
| 12 · reviews | No review model, completed-order eligibility check, moderation interface, or moderation audit history. |
| 13 · support | Customer ticket create/list/detail and admin reply/status, with shared role-specific screen and ownership regression. No threaded replies, notifications or dedicated customer ticket-detail page. Ticket status filter applies to admin listing only. |
| 14 · notifications | No dispatch queue, durable in-app inbox, send endpoint, delivery history, or live channel integration. The uncalled notification stub logs an in-app message and rejects the other channels. |
| 15 · tax | Percentage persists, is used in checkout, and is stored as a per-order snapshot. Admin form is wired. Tax change audit history is missing. |
| 16 · reports | Dashboard count, statuses, completed-order revenue, averages and low stock. JSON report supports dates, best sellers, cash aggregate and completed-order reservation totals. PDF/Excel export, sales trend and inventory report sections, analytics endpoint, and frontend reporting remain missing. JSON fallback identifies its actual format. |
| 17 · backup | No scheduled backup job, admin backup/restore UI or endpoint, isolated restore drill, failure reporting, encrypted storage or key/retention configuration present. |
| 18 · security | Argon2, token purposes, account checks, role/ownership gates, ORM bound parameters, explicit response fields, auth throttling and some audit events now present. Production secret rotation, refresh expiry UX, bulk/per-user rate policy, distributed request limiting, complete audit coverage, and operational data protection require follow-up. |
| 19 · learning objectives | Sessions, FastAPI decorators, auth, menu/orders, weather/cash and JSON reports demonstrated. Async timing/retry decorators and Semaphore/TaskGroup workflow are absent. The separate CLI source remains outside the web change scope. |
| 20–23 · acceptance, scope, process and delivery | Automated SQLite tests and frontend build evidence are available. PostgreSQL schema/concurrency/recovery, full browser acceptance, externally deployed delivery, reports/exports and missing role workflows block acceptance. Setup documentation and environment examples exist. Production rollout is incomplete. Git has a configured remote but implementation files are untracked. Approval chronology and the exact historical build order cannot be established from the current Git history. |

## Database and migrations

All 12 documented domain tables have ORM models and initial PostgreSQL DDL. The follow-up migration adds the cooked status, order snapshots and a `tax_configuration` singleton. Relationships and constraints were checked in code and in SQLite where supported. Table definitions and constraints must still be compared against an actual migrated PostgreSQL catalog.

| Model | Evidence or remaining deviation |
|---|---|
| users | Unique username/email and role check. Staff only soft-deactivated. Application UUID defaults differ from documented database-generated UUIDs. |
| categories | Unique name and food relationship. Description is VARCHAR(500) where the design calls for TEXT. Inactive categories excluded from public menu. |
| foods | Foreign key, positive price, visibility and soft deletion. No composite category/availability index. Description size differs, and the app uses SQLAlchemy Float where the design calls for REAL. |
| customizations | Food relationship, price delta and required flag. Duplicate selections and cross-food selections are rejected in checkout. Separate option management missing. |
| ingredients | Active flag and threshold scan. API rejects negative stock. Database has no matching nonnegative constraint and no documented partial low-stock index. Demo recipe units and the placeholder lassi ingredient need production data cleanup. |
| recipes | Both foreign keys and unique food/ingredient pair. Validated API writes. Database lacks explicit adjustment/quantity bounds. |
| orders | Customer relationship, monetary, fulfillment and status checks, confirmation and cancellation timestamps. Delivery address uses VARCHAR. Snapshots added via migration. FIFO has a deterministic tie-break, with real PostgreSQL concurrency pending. |
| order_items | Order and food foreign keys, positive quantity and line subtotal check. Customizations use JSON strings, differing from nullable PostgreSQL UUID array in the design. Historical food names and customization descriptions can change with catalog data. |
| payments | Unique order association, method/status checks and verifier foreign key. SQLite regression verifies pending receipt and audit. Existing legacy amounts require reconciliation. |
| delivery_zones | Unique names; positive maximum distance/rate and nonnegative minimum. Zones are radius based. |
| support_tickets | Customer foreign key, state constraint and timestamps. Only resolved/closed replies set resolved time. |
| audit_logs | Actor foreign key and PostgreSQL JSONB with SQLite variant. The original ORM inherited an updated_at column absent from the initial PostgreSQL DDL. The mapping now uses only created_at as documented. Live PostgreSQL audit writes remain unverified. |

Most ORM tables inherit both timestamps and use application UUID generation. Indexes, description widths, server defaults, foreign-key delete policies, and ORM-versus-DDL parity need catalog verification. The initial migration already contains foreign keys absent from the original ORM. The follow-up migration was compiled offline. Legacy CLI import is described as a mapping and has no executable import utility.

## API and frontend coverage

| Contract / route group | Integration and gaps |
|---|---|
| Auth §4 | Register/login wired, API refresh works with JSON body, frontend refresh retry and logout revocation missing. There is no OAuth2 form endpoint for Swagger's OAuth password form, which currently points to the JSON login endpoint. |
| Menu §5.1–5.3 | Category/list/detail, search, price filters, bounded paging and stock availability flag. Frontend uses category and list with unavailable foods included; dedicated detail, search and price UI absent. |
| Orders §5.4–5.9 | Versioned quote/create/history/detail/modify/cancel/track with existing unversioned aliases. Customer quote, history, tracking, modification and cancel are wired. API accepts customization changes; the customer page currently edits quantity. Cancel response does not expose the documented refund/restoration flags. Tracking ETA is null for pickup. |
| Support §5.10–5.12 | Customer create/list/detail and admin reply exist. Frontend uses create/list/reply. Distinct support detail screen absent. |
| Admin §6.1–6.3 | Statistics, order list/status and cash receipt are wired. Admin list lacks the complete filtering/pagination contract. Customer profile, staff management and inventory screens are absent. |
| Admin §6.4–6.11 | Ingredient create/list/update, recipe list/replacement, food list/create/update/soft-delete routes implemented, including versioned paths. These are backend-only. Category and customization management are incomplete. |
| Admin §6.12–6.19 | Staff list/create/deactivate, persistent tax get/update, delivery zone list/create/update available. Only tax currently has frontend form integration. |
| Admin §6.20–6.22 | JSON reports work. PDF/Excel, detailed analytics and notification dispatch endpoints missing. |
| Kitchen §7 | Queue, start, update, status and active-order routes used by the dashboard. API gives 409 for capacity/FIFO and lists prepared lines. Extras display as counts, leaving kitchens without option names. |
| WebSocket §8 | API/client integrated with persisted latest-state pushes. Rapid intermediate statuses can be coalesced by the two-second polling design. The browser uses the new subprotocol; the API's query token needs an explicit deployment setting. |
| API conventions §1–3, 9–12 | Versioned routes appear in OpenAPI, with existing unversioned aliases for clients. FastAPI validation responses retain a list in `detail`; timestamp/path now appear on handled errors. Suggested machine codes and full rate-limit policy are incomplete. Global unexpected errors and Swagger schemas for several response shapes still need work. |

Source reviewed includes the [backend API](../backend/src/dhaba/backend/api), [services](../backend/src/dhaba/backend/services), [models](../backend/src/dhaba/backend/models), [migrations](../backend/migrations), [frontend routes](../frontend/src/app), and [API client](../frontend/src/lib/api.ts). The project uses wrapping layouts, responsive grids and mobile-width containers. Overflow at real mobile sizes, keyboard and screen-reader access, hydration, and button behavior in a browser were not verified.

## Security and transactional findings

| Severity | Finding |
|---|---|
| Critical at baseline, repaired in source and exercised where noted | Access control for tracking and payment objects was incomplete, staff JSON could expose hashes, auth omitted awaiting a repository query, and the default signing secret was fixed. Object ownership, role gates, staff projections, async lookup and unique secret configuration now exist. Seed passwords now must be supplied explicitly. Existing demo accounts or deployments with the old secret need separate credential rotation. |
| High | The original audit-log mapping differed from the PostgreSQL migration. Its column set now matches the offline DDL. Catalog and migration verification are required. The current use of row/advisory locks must be tested on real PostgreSQL under concurrent stock and kitchen requests. No verified safe backup or recovery system exists. |
| High | Access and refresh tokens remain in browser local storage. Frontend auto-refresh and session revocation are absent. Query-token compatibility can expose credentials to intermediaries if enabled. WSS, origin allowlisting and proxy log redaction must be verified in deployment. Auth rate limiting is IP-based and uses per-process memory by default; per-user/status/notification limits and shared operational configuration remain open. |
| High | Administrative auditing covers selected menu, inventory, delivery, order, staff, payment and support events. Tax, reviews, backup/restore, actor change history and audit permissions still need a complete design. There is no operating procedure for legacy order totals, stock reservations or cash correction. |
| Medium | Application data lookups use ORM-bound values, including menu search and status filters. Raw SQL inspected was fixed migration SQL and the advisory lock uses a bound constant. This is a code inspection plus behavioral evidence. A dedicated security acceptance suite, dependency advisory review and production logs inspection remain open. |

## Test results

| Run | Result |
|---|---|
| Initial web backend | **18 passed, 9 failed.** Failures were registration success/duplicate username, login success/wrong password/nonexistent user, protected route with token, inventory guard, delivery-fee quote and pickup quote. The test fixture was SQLite. |
| First repair checkpoint | **26 passed, 1 failed.** A UUID string reached an ORM UUID bind parameter in the inventory test. Typed order input fixed the product path. |
| Original suite after fixes | **27 passed on SQLite.** Several original tests are smoke assertions, imports, constants or an empty body. The original insufficient-stock case uses a nonexistent food. New regressions exercise the actual rules. |
| Final web backend | See final verification below. All original cases and audit regressions were included. |
| Initial frontend | Lint reported **23 errors and 14 warnings**. The production build encountered a telemetry path permission error; an isolated retry exposed three syntax errors and two external Google font fetch failures. |
| Final frontend | See final verification below. The Windows build uses a writable telemetry directory and the Next.js worker-thread option so it can run without spawning its TypeScript CLI child process. No TypeScript validation was skipped. |
| Local HTTP smoke | **10 frontend routes returned 200** and **3 backend smoke checks returned 200** using a dedicated SQLite seed. Headless Chrome failed before navigation with Windows Crashpad/Mojo access denied (0x5). A TCP-level WebSocket session and visual/mobile flows were not verified. |
| Alembic offline | PostgreSQL DDL compiled for both revisions, from base to head. This is SQL generation. |
| Alembic online | **Blocked.** psycopg received connection refused at both `::1:5432` and `127.0.0.1:5432` (10061). No configured PostgreSQL URL, local service, server binary, Docker, or usable WSL PostgreSQL instance was available. No PostgreSQL schema, concurrency or restore tests ran. |
| Separate CLI suite | **3 collection errors** in services, kitchen and app due to the original `retry` decorator raising `NotImplementedError`. The targeted first four test modules were attempted separately and encountered Windows temporary-directory permissions during fixture setup. No CLI passes are claimed. |

SQLite can run every original web test, plus the behavior regressions. Checks that still need real PostgreSQL include fresh upgrade and upgrade from the original revision, actual catalog/FK/default/index comparison, pool/lifespan behavior, simultaneous checkout/cancel/modify/verify, competing kitchen workers, cross-process status behavior, seed against the migrated schema, backup schedule and restore validation. Checks also pending include live Maps/weather, production security and TLS, PDF/Excel export, responsive browser verification and full user, kitchen and admin acceptance.

## Required fixes in release order

1. **P0 · Validate PostgreSQL.** Apply the revised migration chain to clean and existing isolated databases, and verify catalog parity, audit writes and simultaneous order/kitchen operations. Reconcile legacy stock and cash records with the operator before enabling legacy order changes.
2. **P0 · Establish recoverability.** Configure encrypted automated daily backups, enforce least-privilege operator restore, test recovery in isolation, and verify failure alerts and retention.
3. **P1 · Finish V1 workflows.** Add missing admin screens for catalog, inventory, recipes, staff, delivery and reports, kitchen customization names, customer profiles and review moderation. Decide and document the conflicting notification, export, refund and payment state requirements and fulfill the final baseline.
4. **P1 · Complete operational security.** Verify socket transport and WSS, proxy redaction, token renewal/revocation, multi-worker abuse controls, complete administrative audit events, production credentials and database roles. Validate configured Maps and weather behavior and put appropriate timeouts, telemetry and monitoring in place.
5. **P1 · Run release acceptance.** Execute customer, kitchen and admin browser flows across phone and desktop sizes against the migrated backend, and verify deploy/recovery documentation, report exports, production build and reproducible dependencies.
6. **P1 · Publish authorized source through the normal release workflow.** The currently configured remote tracks the documentation commit. The repaired implementation, test and report files remain local and untracked pending authorization.

## Git audit

Repository branch `master`, tracking `origin/master`. Initial local tip `529d8af9837bdeb4dfbbccf48dbb7c35fe4573f2` (“Initialize Dhaba Express V1: preserve dhaba-starter CLI project + add design docs + spec + plan”). Configured fetch and push remote `https://github.com/Muhammadumerakmal/Dhaba-Express`. The remote's live state was not queried. Initial status showed modified `docs/tasks.md` and 108 visible untracked files, mainly the full backend/frontend trees and README. Git warned that the existing `backend/.pytest_cache` was unreadable. Final file inventory is below. No commit, push or reset was performed.

## Final verification and working-tree inventory

### Final checks

- Web backend: **38 passed, 0 failed, 0 skipped**, in isolated SQLite, including 11 audit regression cases. The nine reproduced baseline failures now pass in that environment.
- Frontend: **ESLint passed with zero diagnostics. Production build passed**, including TypeScript and prerendering, with `DHABA_BUILD_WORKER_THREADS=1`. The sandbox default could not spawn the TypeScript CLI child process. Frontend HTTP smoke checks passed on every listed app route.
- PostgreSQL: migration SQL generated successfully. All 13 ORM table column-name sets matched the generated DDL. The online attempt failed at connection establishment, before applying any migration.
- Dependency lock: `uv lock --check --offline` passed and frozen export resolved `wsproto==1.3.2`. The WebSocket dependency was missing in the original runtime and is now declared and locked. This workspace could not download the wheel because its network tunnel connection was refused. The ASGI WebSocket regression passed. Wire-level Uvicorn upgrades require a runtime with the installed dependency. [wsproto release metadata](https://pypi.org/project/wsproto/1.3.2/)
- Separate CLI: **3 collection errors** in the full suite. The 22 cases in the separately attempted first four modules were blocked by Windows temporary-directory access during setup. No CLI results are counted in the web total.

### Git working tree

The checked-out branch was still `master`, with 0 commits ahead and 0 behind the local `origin/master` ref. The 9 tracked files and the 118 visible untracked files are listed below. Ignored dependencies, generated build output, caches and local databases are outside the list.

<details>
<summary>Tracked files</summary>

```text
M .gitignore
  .gitkeep
  docs/.gitkeep
  docs/Database.md
  docs/api-design.md
  docs/architecture.md
  docs/plan.md
  docs/spec.md
M docs/tasks.md
```

</details>

<details>
<summary>Untracked files</summary>

```text
README.md
backend/.env.example
backend/alembic.ini
backend/migrations/README
backend/migrations/env.py
backend/migrations/script.py.mako
backend/migrations/versions/8950ec194a26_create_initial_tables.py
backend/migrations/versions/af4727c815f2_order_cooked_status.py
backend/pyproject.toml
backend/src/dhaba/backend/__init__.py
backend/src/dhaba/backend/api/__init__.py
backend/src/dhaba/backend/api/admin.py
backend/src/dhaba/backend/api/auth.py
backend/src/dhaba/backend/api/delivery.py
backend/src/dhaba/backend/api/deps.py
backend/src/dhaba/backend/api/inventory.py
backend/src/dhaba/backend/api/kitchen.py
backend/src/dhaba/backend/api/menu.py
backend/src/dhaba/backend/api/orders.py
backend/src/dhaba/backend/api/payments.py
backend/src/dhaba/backend/api/support.py
backend/src/dhaba/backend/api/weather.py
backend/src/dhaba/backend/api/websocket.py
backend/src/dhaba/backend/core/config.py
backend/src/dhaba/backend/core/database.py
backend/src/dhaba/backend/core/rate_limit.py
backend/src/dhaba/backend/core/security.py
backend/src/dhaba/backend/db/__init__.py
backend/src/dhaba/backend/db/seed.py
backend/src/dhaba/backend/main.py
backend/src/dhaba/backend/models/__init__.py
backend/src/dhaba/backend/models/audit_log.py
backend/src/dhaba/backend/models/base.py
backend/src/dhaba/backend/models/category.py
backend/src/dhaba/backend/models/customization.py
backend/src/dhaba/backend/models/delivery_zone.py
backend/src/dhaba/backend/models/food.py
backend/src/dhaba/backend/models/ingredient.py
backend/src/dhaba/backend/models/order.py
backend/src/dhaba/backend/models/order_item.py
backend/src/dhaba/backend/models/payment.py
backend/src/dhaba/backend/models/recipe.py
backend/src/dhaba/backend/models/support_ticket.py
backend/src/dhaba/backend/models/tax_configuration.py
backend/src/dhaba/backend/models/user.py
backend/src/dhaba/backend/repositories/__init__.py
backend/src/dhaba/backend/repositories/audit_log.py
backend/src/dhaba/backend/repositories/category.py
backend/src/dhaba/backend/repositories/customization.py
backend/src/dhaba/backend/repositories/delivery_zone.py
backend/src/dhaba/backend/repositories/food.py
backend/src/dhaba/backend/repositories/ingredient.py
backend/src/dhaba/backend/repositories/order.py
backend/src/dhaba/backend/repositories/payment.py
backend/src/dhaba/backend/repositories/recipe.py
backend/src/dhaba/backend/repositories/support_ticket.py
backend/src/dhaba/backend/repositories/user.py
backend/src/dhaba/backend/schemas/__init__.py
backend/src/dhaba/backend/schemas/admin.py
backend/src/dhaba/backend/schemas/auth.py
backend/src/dhaba/backend/schemas/delivery.py
backend/src/dhaba/backend/schemas/inventory.py
backend/src/dhaba/backend/schemas/menu.py
backend/src/dhaba/backend/schemas/order.py
backend/src/dhaba/backend/schemas/payment.py
backend/src/dhaba/backend/schemas/support.py
backend/src/dhaba/backend/schemas/weather.py
backend/src/dhaba/backend/services/__init__.py
backend/src/dhaba/backend/services/admin.py
backend/src/dhaba/backend/services/auth.py
backend/src/dhaba/backend/services/delivery.py
backend/src/dhaba/backend/services/inventory.py
backend/src/dhaba/backend/services/kitchen.py
backend/src/dhaba/backend/services/menu.py
backend/src/dhaba/backend/services/order.py
backend/src/dhaba/backend/services/payment.py
backend/src/dhaba/backend/services/support.py
backend/src/dhaba/backend/services/weather.py
backend/src/dhaba/backendschemas/inventory.py
backend/tests/__init__.py
backend/tests/conftest.py
backend/tests/test_audit_regressions.py
backend/tests/test_auth.py
backend/tests/test_business_rules.py
backend/tests/test_inventory.py
backend/tests/test_kitchen.py
backend/uv.lock
docs/final-quality-audit.md
frontend/.env.example
frontend/.gitignore
frontend/AGENTS.md
frontend/README.md
frontend/eslint.config.mjs
frontend/next.config.ts
frontend/package-lock.json
frontend/package.json
frontend/public/file.svg
frontend/public/globe.svg
frontend/public/next.svg
frontend/public/vercel.svg
frontend/public/window.svg
frontend/src/app/admin/orders/page.tsx
frontend/src/app/admin/page.tsx
frontend/src/app/cart/page.tsx
frontend/src/app/checkout/page.tsx
frontend/src/app/favicon.ico
frontend/src/app/globals.css
frontend/src/app/kitchen/page.tsx
frontend/src/app/layout.tsx
frontend/src/app/login/page.tsx
frontend/src/app/orders/page.tsx
frontend/src/app/page.tsx
frontend/src/app/register/page.tsx
frontend/src/app/support/page.tsx
frontend/src/app/tracking/[orderId]/page.tsx
frontend/src/lib/api.ts
frontend/src/lib/shop.ts
frontend/tsconfig.json
```

</details>
