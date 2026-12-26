# Dhaba Express V1 — Tasks.md

Follow the approved workflow: **Spec → Review → Design → Review → Tasks → Build → Validate**

Complete one task at a time. Test each milestone before moving forward. Do not change approved specifications without updating the documentation first.

---

## Milestone 1 — Project Setup

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T1.1** | Initialize GitHub repository with `dhaba-express` project | None | New Git repo with initial commit of spec.md, plan.md, docs/ | Repo exists on GitHub; local clone has all approved docs | Partial. Local branch and remote configured. Implementation remains untracked. |
| **T1.2** | Create Next.js project structure with TypeScript + Tailwind CSS | T1.1 | `npx create-next-app@latest dhaba-frontend --typescript --tailwind --app` produces Next.js app | `cd dhaba-frontend && npx next dev` starts successfully on http://localhost:3000 | Verified. Project, lint and production build. |
| **T1.3** | Create FastAPI backend project skeleton with SQLAlchemy + PostgreSQL | T1.1 | `pyproject.toml` with dependencies: `fastapi`, `sqlalchemy`, `psycopg2-binary`, `python-jwt`, `argon2-cffi` | `uv sync` completes without errors; `python -c "from dhaba.backend.app import app"` imports without error | Partial. FastAPI boot and SQLite HTTP verified. PostgreSQL boot blocked. |
| **T1.4** | Configure environment variables (.env.example) | T1.2, T1.3 | `.env.example` with: `DATABASE_URL`, `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `WEATHER_URL`, `STOVES`, `PAYMENT_TIMEOUT` | `cp .env.example .env` works; variables are readable | Verified in source. Backend and frontend examples and required secret settings present. |
| **T1.5** | Configure Git and .gitignore | T1.1, T1.4 | `.gitignore` ignores `.venv/`, `__pycache__/`, `.env`, `*.db`, `*.log`, `report.json`; frontend `node_modules/` | `git status` shows only approved files; no secrets in tracked files | Partial. Ignore rules and lockfile visibility checked. Implementation remains untracked. |
| **T1.6** | Verify both applications start without errors | T1.2, T1.3, T1.4, T1.5 | Frontend: `next dev` runs; Backend: `uv run main.py` or `uv run pytest` works | Both apps start; no import errors; database connection string configured | Partial. Both local servers and smoke routes verified with SQLite. PostgreSQL unavailable. |

**Milestone 1 Release acceptance criteria:** All T1.x tasks pass; both frontend and backend applications start without errors.

---

## Milestone 2 — Database Foundation

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T2.1** | Create SQLAlchemy model definitions for all 12 tables | None (but reference docs/database.md) | Python models: `users`, `categories`, `foods`, `customizations`, `ingredients`, `recipes`, `orders`, `order_items`, `payments`, `delivery_zones`, `support_tickets`, `audit_logs` | All models import without error; `__tablename__` matches database schema; relationships defined via `back_populates` | Verified in SQLite. Twelve documented domain models and relationships initialize. |
| **T2.2** | Create Alembic migration setup for PostgreSQL schema | T2.1 | `alembic init migrations`; `env.py` configured with `target_metadata = Base.metadata`; first migration `e0e5c0e1_create_tables.py` generated | `alembic upgrade head` creates all tables in PostgreSQL; `inspector.has_table()` returns True for all 12 tables | Partial. Both PostgreSQL revisions compile offline. Online upgrade blocked. |
| **T2.3** | Implement database session management (get_db dependency) | T2.1, T2.2 | `async def get_db() -> AsyncGenerator[AsyncSession, None]: yield session` with proper cleanup | FastAPI endpoint with `Depends(get_db)` works; session closed after each request; no connection leaks | Verified for SQLite API requests. PostgreSQL pooling unverified. |
| **T2.4** | Implement database transaction strategy (commit on success, rollback on error) | T2.3 | All API endpoints use `try/except/finally` with `db.commit()` on success, `db.rollback()` on error | Invalid operations trigger rollback; valid operations persist data; `db.close()` always executes | Partial. SQLite commit and rollback exercised. PostgreSQL transaction/concurrency checks pending. |
| **T2.5** | Create database initialization seed data (users, categories, sample menu) | T2.2, T2.4 | `init_db()` function inserts: 3 categories, 7 sample foods with prices/cook times, 1 admin user (hashed pw), 2 kitchen staff | `SELECT COUNT()` queries return expected rows; seed data is idempotent (can re-run) | Partial. Seeded a fresh local SQLite database. PostgreSQL and seed rerun unverified. |
| **T2.6** | Verify database schema matches docs/database.md | T2.2, T2.5 | All columns, types, constraints, indexes from database.md present in PostgreSQL | `inspector.get_columns('users')` matches definition; unique constraints enforced; CHECK constraints work; indexes used by queries | Open. Catalog verification blocked and design differences documented. |

**Milestone 2 Release acceptance criteria:** All T2.x tasks pass; database schema fully matches design; session management and transactions work correctly; seed data populates all tables.

---

## Milestone 3 — Authentication and Authorization

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T3.1** | Implement Argon2 password hashing utility | None (preserve learning objective from dhaba-starter) | `hash_password(plain_password)` → Argon2 hash; `verify_password(plain, hash)` → bool | Hashes are unique per call (Argon2 random salt); verification returns True for correct password, False for wrong password | Verified. Argon2 utility used by working registration and login. |
| **T3.2** | Implement user registration endpoint `POST /auth/register` | T2.4, T3.1 | Validates `username` uniqueness, `email` uniqueness, `password >= 8 chars`; creates user with Argon2 hash; returns user JWT tokens | `400` if username taken; `422` if password < 8; `201` with user data + tokens on success | Verified on SQLite. Registration, duplicate username and password validation. |
| **T3.3** | Implement login endpoint `POST /auth/login` | T2.4, T3.1 | Authenticates username/password against Argon2 hash; issues access token (15 min) + refresh token (7 days); never reveals which part is wrong | `401` on wrong credentials (generic "Wrong username or password"); `200` with tokens on success | Verified on SQLite. Valid and invalid login. |
| **T3.4** | Implement JWT authentication middleware (Depends) | T3.2, T2.3 | `current_user` dependency that: decodes JWT, validates token not expired, retrieves user from DB, checks `is_active` | Protected endpoints without valid token return `401`; expired token returns `401`; inactive user returns `403` | Verified on SQLite. Access/refresh separation, persisted account checks and protected routes. |
| **T3.5** | Implement role-based access control middleware | T3.4 | `role_required('admin')`, `role_required('customer')`, `role_required('kitchen_staff')` decorators/dependencies | Non-admin accessing admin endpoint returns `403`; non-customer accessing customer endpoint returns `403`; correct role returns `200` | Verified for exercised customer, kitchen and admin operations on SQLite. Full role matrix pending. |
| **T3.6** | Implement `POST /auth/refresh-token` endpoint | T3.3 | Accepts valid refresh token; issues new access token; revokes used refresh token (or rotates) | `401` on invalid/expired refresh token; `200` with new access token on success | Verified on SQLite. JSON refresh returns a usable access token. |
| **T3.7** | Test authentication flow end-to-end | T3.2, T3.3, T3.4, T3.5 | Register → Login → Access protected resources → Refresh token → Logout | Full flow works; tokens validated; role checks enforced; password hashing correct | Partial. API-side auth passes. Browser account workflows and deployment verification pending. |

**Milestone 3 Release acceptance criteria:** All T3.x tasks pass; authentication flow works end-to-end; RBAC enforced; Argon2 hashing correct; token lifecycle managed.

---

## Milestone 4 — Menu and Customer Ordering

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T4.1** | Implement food retrieval endpoints | T3.4 | `GET /api/v1/menu/categories`, `GET /api/v1/menu/foods`, `GET /api/v1/menu/foods/{id}` | Returns paginated lists; filtering by category/availability works; search by name works; `404` on missing food | Verified in API. Menu search, availability and soft delete exercised. |
| **T4.2** | Implement customer order placement `POST /api/v1/orders` | T3.4, T2.4, T2.5, T5.1, T5.2 | Validates: dish exists, quantity 1-20, portion size available, customizations valid; calculates total (price × quantity + customization deltas + tax + delivery); creates order with status `placed`; reserves ingredients | `400` if insufficient ingredients; `400` if invalid customization; `201` with order ID, status `placed`, total on success; ingredients decremented transactionally | Verified for exercised pickup and mocked delivery checkout in SQLite. Live delivery pending. |
| **T4.3** | Implement order modification `POST /api/v1/orders/{id}/modify` | T3.4, T4.2 | Only allowed before preparation starts (status != `preparing`, `cooked`, `ready`, `out_for_delivery`, `delivered`, `picked_up`); updates items, recalculates total | `400` if order already in prep or later; `404` if order not found or not user's; `200` with updated order on success | Partial. SQLite quantity/stock/tax changes verified. Browser customization edits and legacy reconciliation open. |
| **T4.4** | Implement order cancellation `POST /api/v1/orders/{id}/cancel` | T3.4, T4.2 | Before restoration rules: `before_preparation` → full refund + restore ingredients; `after_preparation_begin` → no restoration, status → `cancelled` | `400` if order in final statuses (`delivered`, `picked_up`); `200` with status `cancelled` and `ingredients_restored` flag | Partial. SQLite cancellation during and before preparation verified. Cash refund and concurrency pending. |
| **T4.5** | Implement order tracking `GET /api/v1/orders/{id}/track` | T2.4, T4.2 | Returns current status, last updated timestamp, estimated delivery minutes | `200` with `current_status`, `last_updated`, `estimated_delivery_minutes`; WebSocket connection possible from this endpoint | Partial. Ownership and persisted status verified. Browser tracking transport pending. |
| **T4.6** | Implement customer order history `GET /api/v1/orders` | T3.4 | Paginated list of current user's orders with optional status filter | `200` with paginated orders; `skip`/`limit` work; `status` filter narrows results; empty list if no orders | Verified in SQLite API. History page compiles and serves on HTTP. |
| **T4.7** | Test menu and ordering flow end-to-end | T4.1, T4.2, T4.3, T4.4, T4.5, T4.6 | Customer browses menu → places order → modifies if needed → cancels if needed → tracks order → views history | All business rules enforced; invalid orders rejected; modifications blocked at correct status; cancellations follow restoration rules; tracking updates correctly | Open. Full browser and PostgreSQL ordering flow pending. |

**Milestone 4 Release acceptance criteria:** All T4.x tasks pass; customers can browse menu, place valid orders, modify/cancel before prep starts, track orders, and view order history. Invalid orders rejected per business rules.

---

## Milestone 5 — Inventory and Recipes

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T5.1** | Implement recipe model and CRUD endpoints | T2.1, T2.4 | `GET /api/v1/admin/recipes`, `PUT /api/v1/admin/recipes/{food_id}` | Admin can create/read/update recipe ingredient requirements; each food has recipe rows for required ingredients; `UNIQUE(food_id, ingredient_id)` constraint | Partial. Recipe list and transactional replacement verified on SQLite. Admin UI and full integration pending. |
| **T5.2** | Implement ingredient model and CRUD endpoints | T2.1, T2.4 | `GET /api/v1/admin/ingredients`, `PUT /api/v1/admin/ingredients/{id}` | Admin can view all ingredients with `current_stock`, `minimum_stock`; update stock levels; low-stock flag logic | Partial. API creation, update and low-stock listing present. Admin workflow pending. |
| **T5.3** | Implement ingredient stock deduction on order confirmation | T4.2, T5.1, T5.2 | When order moves from `placed` → `confirmed`: transactionally deduct ingredients based on recipes × quantity × portion size × customizations; if any ingredient insufficient → rollback order confirmation, return error | `400` "Insufficient stock for one or more ingredients" if not enough stock; ingredients decremented correctly on success; no partial deductions | Verified sequentially on SQLite. PostgreSQL concurrent reservations pending. |
| **T5.4** | Implement low-stock alert logic | T5.2, T5.3 | When `current_stock <= minimum_stock` → flag `is_low_stock = true`; admin notified via API or logs | Query `SELECT * FROM ingredients WHERE current_stock <= minimum_stock` returns alerts; `is_low_stock` computed column or view works | Partial. SQLite threshold view verified. Automatic notifications missing. |
| **T5.5** | Implement stock restoration for eligible cancellations | T4.4, T5.3 | If order cancelled before preparation starts → restore all deducted ingredients to `current_stock`; if cancelled after preparation begins → no automatic restoration | `UPDATE ingredients SET current_stock = current_stock + restored_quantity` executed; `ingredients_restored = True` in cancel response if before prep; `False` if after prep | Verified for new order snapshots on SQLite. Legacy and concurrent cases open. |
| **T5.6** | Implement portion size × customization adjustment calculations | T5.1, T5.3 | `base_quantity` + (`adjust_per_portion` × portion_size_increment) + (`adjust_per_customization` × number_of_customizations) → final required quantity | Calculation logic tested with various portion sizes and customization counts; correct quantities deducted for each combination | Verified on SQLite API. Portion and per-unit extras affect reservations. |
| **T5.7** | Test inventory and recipe flow end-to-end | T5.1, T5.2, T5.3, T5.4, T5.5 | Admin sets up ingredients/recipes → customer orders → ingredients deducted → low-stock alerts trigger → cancellation restores stock (if eligible) → insufficient stock blocks order | All inventory rules enforced; deductions transactional; restoration follows agreed rules; low-stock alerts functional | Open. PostgreSQL and operator UI integration pending. |

**Milestone 5 Release acceptance criteria:** All T5.x tasks pass; ingredient recipes configured; stock deducted transactionally on order confirmation; low-stock alerts functional; cancellation restoration follows agreed rules (before/after preparation).

---

## Milestone 6 — Payments and Kitchen Processing

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T6.1** | Implement cash payment methods (advance_deposit, cod, pickup) | T3.4, T4.2 | Payment record created with `order_id`, `method`, `status: pending`; amount from order total; linked to order (one payment per order) | `201` on payment creation; `400` if payment already exists for order; payment status `pending` initially | Verified in SQLite. Cash method and fulfillment rules used in checkout. |
| **T6.2** | Implement payment verification workflow (admin/authorized staff) | T3.5, T6.1 | Admin marks payment `verified` after cash received; order status `placed` → `confirmed` only after payment verified (for advance_deposit); COD/pickup verified on delivery/pickup | `PUT /api/v1/payments/verify/{payment_id}` → `status: verified`; order transitions to `confirmed` only when payment verified (advance deposit flow) | Partial. Admin-only cash receipt and customer denial verified. Delegated permission and separate Verified step missing. |
| **T6.3** | Implement FIFO kitchen queue with max 2 simultaneous preparing | T3.4, T4.2, T6.2, T7.1-7.4 | Orders in `waiting` status ordered by `confirmed_at` (FIFO); `Semaphore(config.STOVES)` limits to 2 simultaneous `preparing`; `TaskGroup` runs `delivery_minutes` + `process_order` concurrently; failure of one order does not stop others | `POST /kitchen/orders/{id}/start` → `409` if 2 orders already preparing; FIFO ordering enforced; concurrent processing works; one order failure isolates to that order | Partial. FIFO and two-stove behavior verified sequentially. PostgreSQL parallel claims pending. |
| **T6.4** | Implement process_order async function (payment, stove, cook, delivery) | T6.2, T6.3 | Moves order from `placed` → `confirmed` → `waiting` → `preparing` → `cooked` → `ready` → `out_for_delivery`/picked_up → `delivered`; takes payment; waits for stove; cooks (cook_seconds delay); waits for rider (0.2s); sets delivered | Each status transition validated; payment taken before cooking; semaphore acquired/released; TaskGroup handles delivery minutes; one order failure does not block others | Open. Semaphore/TaskGroup automation and failure isolation are absent. |
| **T6.5** | Implement kitchen status endpoint `GET /api/v1/kitchen/status` | T6.3 | Returns `orders_preparing`, `orders_waiting`, `max_simultaneous_preparing` | `200` with correct counts; reflects real-time kitchen state; FIFO ordering visible | Verified in SQLite API. Queue and capacity responses exercised. |
| **T6.6** | Test payments and kitchen flow end-to-end | T6.1, T6.2, T6.3, T6.4 | Advance deposit: pay → verify → order confirmed; COD: order placed → payment pending → verified on delivery; Kitchen: orders queued → 2 prepare simultaneously → others wait → one finishes → next starts | Payment verification transitions order correctly; kitchen FIFO works with max 2 preparing; concurrent processing isolates failures; status transitions correct | Partial. SQLite API lifecycle verified. Full runtime and concurrent acceptance open. |

**Milestone 6 Release acceptance criteria:** All T6.x tasks pass; cash payment methods work; payment verification transitions orders; FIFO kitchen queue enforces max 2 preparing; async processing with TaskGroup works; one order failure does not stop others.

---

## Milestone 7 — Delivery and Live Tracking

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T7.1** | Implement delivery zone configuration endpoints | T3.5, T2.4 | `GET /api/v1/admin/delivery-zones`, `POST /api/v1/admin/delivery-zones`, `PUT /api/v1/admin/delivery-zones/{id}` | Admin can create/update delivery zones with `max_distance_km`, `rate_per_km`, `min_fee_cents`; validation: distance > 0, rate > 0, min fee >= 0 | Partial. Zone endpoints and validation exist. Operator UI and PostgreSQL execution pending. |
| **T7.2** | Implement delivery fee calculation (per-km + minimum fee) | T7.1, T4.2 | `delivery_fee_cents = max(rate_per_km × delivery_distance_km, min_fee_cents)`; if `pickup_delivery = 'pickup'` → `delivery_fee_cents = 0` | Calculation correct for various distances; pickup has zero fee; delivery beyond max_distance_km rejected (or fallback to pickup available) | Verified on SQLite with mocked Maps distance. Live provider pending. |
| **T7.3** | Implement maximum delivery distance check | T7.1, T4.2 | Orders with `delivery_distance_km > max_distance_km` cannot use delivery; `pickup_delivery` forced to `'pickup'`; customer notified | `400` if delivery requested beyond limit; order placed with `pickup_delivery: 'pickup'`; clear error message | Verified on SQLite with mocked out-of-range route. Live provider pending. |
| **T7.4** | Implement weather-based delivery estimate | T3.4, T6.3, T6.4 | Call dedicated weather API (via `WEATHER_URL`); if rain → 50 min estimate; if no rain → 30 min estimate; if API unavailable → 30 min default + warning log; weather failure must never stop order processing | `GET /api/v1/weather/estimate?lat=24.86&lng=67.01` → `estimated_minutes: 30 or 50`; `weather: 'rain'/'no_rain'/'api_unavailable'`; fallback to 30 min works; order processing continues despite weather failure | Verified with mocked rain, clear and fallback responses. Live conditions unverified. |
| **T7.5** | Implement WebSocket `WS /ws/orders/{order_id}` for live updates | T3.4, T4.6 | Connection with JWT token; server broadcasts status changes; client receives updates without manual refresh; reconnecting customers receive latest persisted status from DB | WebSocket connection established with valid token; status changes pushed to client; disconnect/reconnect receives latest status from DB; no manual page refresh needed | Partial. ASGI ownership/push/reconnect test passes. Uvicorn and proxy transport pending. |
| **T7.6** | Build customer tracking page (Next.js component) | T1.2, T4.5, T7.5 | Page shows real-time order status, estimated delivery time, live map position (Google Maps); updates automatically | Next.js page at `/tracking/[orderId]` loads; WebSocket connects; status updates appear live; estimated time displays; Google Maps shows delivery route (optional if API key not configured) | Partial. Page builds and serves with socket client. Interactive browser test blocked. |
| **T7.7** | Test delivery and tracking flow end-to-end | T7.1-T7.6 | Customer places delivery order → delivery fee calculated → weather estimate applied → WebSocket updates status → tracking page shows live updates | Delivery fee correct per zone; weather estimate applied; live tracking updates without refresh; distance check enforced; fallback behaviors work | Open. Live provider and browser verification pending. |

**Milestone 7 Release acceptance criteria:** All T7.x tasks pass; delivery zones configured; fees calculated correctly; max distance enforced; weather estimates with fallbacks; WebSocket live tracking works; customer tracking page functional.

---

## Milestone 8 — Admin Dashboard and Supporting Features

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T8.1** | Implement admin dashboard stats endpoint `GET /api/v1/admin/dashboard/stats` | T2.4, T4.2, T6.2, T6.3 | Returns `total_orders`, `orders_by_status` (all 10 statuses), `total_revenue_cents` (delivered+picked-up only), `average_order_value_cents`, `low_stock_ingredients_count` | `200` with correct counts; revenue only from delivered+picked-up; low-stock count from ingredients query | Partial. Stats implemented and completed-order revenue exercised via reporting. Full analytics missing. |
| **T8.2** | Implement support ticket CRUD endpoints | T3.4, T2.4 | `POST /api/v1/support/tickets` (customer submits), `GET /api/v1/support/tickets` (user's tickets), `GET /api/v1/support/tickets/{id}` (with admin reply), admin reply updates | Customer can submit tickets; user sees their tickets; admin can reply; `admin_reply` field populated; `resolved_at` set when status → `resolved` | Verified for SQLite ticket creation, owner read and admin reply. Browser workflow pending. |
| **T8.3** | Implement tax configuration endpoints | T3.5, T2.4 | `GET /api/v1/admin/taxes`, `PUT /api/v1/admin/taxes` → updates `tax_percentage`; tax calculated at checkout; historical orders retain original tax | `200` with current `tax_percentage`; update works; new orders use new percentage; historical orders unchanged; tax appears separately in order summary | Verified on SQLite. Persistence and historical rate retention exercised. |
| **T8.4** | Implement report generation endpoints | T2.4, T4.2, T6.2 | `GET /api/v1/admin/reports?date_from=...&date_to=...&format=json|pdf|excel`; Revenue from delivered/picked-up only; best-selling items; ingredient consumption; inventory status; payment reports | `200` with report in requested format; JSON summary works; PDF/Excel generation (optional per spec rule — if libraries not available, JSON fallback) | Partial. JSON totals, best sellers, reservation usage and payments exercised. PDF/Excel and trend reports missing. |
| **T8.5** | Implement staff management endpoints | T3.5, T2.4 | `GET /api/v1/admin/staff`, `POST /api/v1/admin/staff` (admin creates staff account), `DELETE /api/v1/admin/staff/{id}` (soft deactivate) | Only admin can create staff; staff accounts have `role: kitchen_staff`; deactivation sets `is_active: False`; created staff can login with their credentials | Partial. Staff list rejects hash exposure, and admin create/deactivate routes exist. Full workflow pending. |
| **T8.6** | Implement notification sending (in-app only, V1 scope) | T3.5, T2.4 | `POST /api/v1/admin/notifications/send` → queues event-driven notification; in-app notifications visible in customer dashboard; email/WhatsApp/SMS out of V1 scope | `202` accepted; in-app notification stored; `400` if WhatsApp/SMS requested (out of scope); event-driven (does not block order processing) | Open. Durable notifications and send endpoint missing. |
| **T8.7** | Google Maps Platform distance calculation integration | T7.1, T7.2 | Map-based distance calculation for delivery zones; `distance_km` between restaurant (Karachi coords) and customer address; used for fee calculation | Distance computed via Maps API or static calculation; used in `POST /api/v1/orders`; fee calculated correctly; fallback to max distance check if API fails | Partial. Maps checkout adapter covered with mocked responses. Live credentials and project configuration unverified. |
| **T8.8** | Test admin workflows end-to-end | T8.1-T8.7 | Admin logs in → views dashboard stats → manages ingredients/recipes/taxes/staff → generates reports → sends in-app notifications; support tickets managed | All admin endpoints functional; RBAC enforced (non-admin gets 403); reports contain correct data; notifications work; staff management correct | Open. Full admin workflows are incomplete and browser test blocked. |

**Milestone 8 Release acceptance criteria:** All T8.x tasks pass; admin dashboard functional; stats calculated correctly; support tickets managed; tax config works; reports generated; staff managed; in-app notifications only (WhatsApp/SMS out of V1 scope).

---

## Milestone 9 — Testing, Security and Deployment

| ID | Description | Dependencies | Expected Outcome | Validation Criteria | Status |
|---|---|---|---|---|---|
| **T9.1** | Implement pytest test suite structure | None | `tests/` directory with conftest.py, test database fixture; tests use `asyncpg` or `psycopg2` for PostgreSQL; test client for FastAPI | `uv run pytest` runs without errors; database fixture creates clean test DB per test; test client works for endpoint testing | Verified. Isolated SQLite fixture and repeatable web pytest suite. |
| **T9.2** | Write authentication tests (registration, login, RBAC, token refresh) | T3.1-T3.7 | Test register with valid/invalid data; login with correct/wrong password; RBAC 403 on wrong role; token refresh works; token expiry returns 401 | All auth endpoints tested; 100% coverage of T3.x business rules; password hashing verified; error responses correct | Verified for exercised registration, login, refresh and RBAC checks. |
| **T9.3** | Write inventory and recipe tests | T5.1-T5.7 | Test recipe creation; ingredient stock deduction; low-stock alerts; cancellation restoration (before/after prep); insufficient stock blocks order; portion/cust adjustment calculations | All inventory business rules tested; deductions transactional; restoration rules enforced; calculations correct; edge cases handled | Partial. Behavioral SQLite checks added. PostgreSQL stock races and full recipe coverage pending. |
| **T9.4** | Write order and payment tests | T4.1-T4.6, T6.1-T6.3 | Test order placement with valid/invalid items; modification/cancellation rules; payment creation/verification; advance deposit flow; COD flow; order status transitions | All order business rules tested; payment workflows correct; status transitions valid; modification/cancellation at correct stages; payment separates from order status | Partial. Order and cash flows exercised in SQLite. Historical reconciliation/parallel coverage pending. |
| **T9.5** | Write kitchen and delivery tests | T6.3-T6.4, T7.1-T7.6 | Test FIFO kitchen queue with max 2 preparing; one order failure isolates; delivery fee calculation; max distance check; weather estimate with fallback; WebSocket status updates | FIFO ordering enforced; max 2 preparing limit; failure isolation; fee calc correct; distance check; weather fallback; WS updates live | Partial. FIFO/capacity and delivery/weather mocks covered. PostgreSQL concurrency and live provider paths pending. |
| **T9.6** | Write admin and security tests | T8.1-T8.7, T9.2 | Test admin-only endpoints return 403 for non-admins; revenue calc only delivered+picked-up; report formats; tax historical preservation; no secrets in logs/errors; rate limiting on sensitive endpoints | RBAC enforced across all admin endpoints; revenue rule correct; reports contain expected data; tax historical preservation; security headers present; rate limits active | Partial. Ownership, rate-limit, audit and admin regressions present. Full acceptance pending. |
| **T9.7** | Implement rate limiting on sensitive endpoints | T9.1, T9.2 | `slowapi` or equivalent: 10x/min auth endpoints; 60x/min other sensitive; IP-based tracking; 429 on exceed | `429` received after rate limit exceeded; legitimate requests continue; different endpoints have appropriate limits | Partial. Auth IP limits exercised. Remaining per-user rules and shared-storage deployment open. |
| **T9.8** | Write end-to-end tests (full user flows) | T1.6-T9.7 | Complete customer flow: register → browse → add to cart → checkout (payment) → order confirmed → kitchen → delivery → tracked; complete admin flow: login → manage → report → notify; verify all acceptance criteria from spec.md §272-291 | Full acceptance criteria verified; customer workflow tested; admin workflow tested; all 22+ acceptance criteria pass; no critical bugs | Open. ASGI workflows and HTTP smoke tests completed. Browser end-to-end suite absent. |
| **T9.9** | Security & deployment checklist | T9.1-T9.8 | Verify: Argon2 hashing; JWT secrets not in source; rate limiting; CORS configured; environment variables for secrets; no debug mode in production; backup strategy documented; deployment instructions for Vercel + Python backend | All security checks passed; deployment config ready; backup strategy documented; env vars configured; production-ready settings applied | Open. Audit completed. Recovery, PostgreSQL acceptance and deployment gate remain. |

**Milestone 9 Release acceptance criteria:** All T9.x tasks pass; full test suite runs; all acceptance criteria from spec.md §272-291 verified; security measures implemented; deployment ready; e2e flows validated.

---

## Audit status

This checklist records the 63 task rows against the local working tree on 26 December 2026. Verified entries apply to the named layer and test environment. A partial entry leaves its acceptance criteria open. See the [final quality audit](final-quality-audit.md) for results, scope conflicts, prioritized defects and release readiness.

- SQLite validated the API behavior shown above. Live PostgreSQL migration, concurrency and recovery checks remain open.
- Frontend lint and production build completed. HTTP route smoke checks passed. Full customer, kitchen and admin browser acceptance remains open.
- The notification and export scope statements in the planning documents conflict with the specification. The unresolved requirements remain open for V1.

<details>
<summary>Original planning and review notes</summary>

The text below records the planning phase. Current results are in the Status column and the audit status above.

## Milestone Order Summary

| Milestone | Focus | Key Deliverables |
|---|---|---|
| **1** | Project Setup | Git repo, Next.js + TS + Tailwind, FastAPI + SQLAlchemy + PG, env vars, gitignore |
| **2** | Database Foundation | SQLAlchemy models, Alembic migrations, session management, seed data, schema validation |
| **3** | Auth & Authorization | Argon2 hashing, JWT tokens, RBAC middleware, refresh tokens, end-to-end auth flow |
| **4** | Menu & Ordering | Menu retrieval, order placement, modification, cancellation, tracking, order history |
| **5** | Inventory & Recipes | Recipe management, ingredient CRUD, transactional stock deduction, low-stock alerts, restoration rules |
| **6** | Payments & Kitchen | Cash payment methods, payment verification, FIFO kitchen queue, max 2 preparing, async processing |
| **7** | Delivery & Tracking | Delivery zones, per-km fees, max distance, weather estimates, WebSocket live tracking, customer tracking page |
| **8** | Admin Dashboard | Dashboard stats, support tickets, tax config, report generation, staff management, in-app notifications, Google Maps |
| **9** | Testing, Security & Deployment | Full pytest suite, auth tests, inventory tests, order/kitchen tests, admin tests, rate limiting, e2e flows, security checklist |

---

## Original planning notes

- [x] Create or update `docs/tasks.md` only — **DONE**
- [x] Do not create project folders — **Task descriptions reference but do not create project folders**
- [x] Do not initialize Next.js or FastAPI — **Milestone 1 tasks describe what to do, actual init happens in Build phase**
- [x] Do not install packages — **No package installation in tasks.md**
- [x] Do not write application code — **Tasks are descriptions; code written in Build phase**
- [x] Do not modify the existing CLI project — **`dhaba-starter` untouched on disk**
- [x] Do not change approved specifications — **All tasks reference approved spec.md and design docs**

---

### Original tasks review

### Overview
The `docs/tasks.md` has been created with 9 sequential milestones containing 63 independently verifiable tasks (T1.1 through T9.9). Each task includes Task ID, Description, Dependencies, Expected Outcome, and Validation Criteria. The breakdown covers all required areas: frontend, backend, database, authentication, inventory, ordering, payments, kitchen, delivery, tracking, and admin work. Automated tests and final acceptance validation are included in Milestone 9.

### Preserved Learning Objectives
All 7 original Python learning objectives from `dhaba-starter` are mapped to web equivalents:
- [x] Database management and sessions → T2.1-T2.6
- [x] Decorators: command, async timer and retry → T3.4, T6.3, T9.2-T9.7
- [x] Registration and authentication → T3.1-T3.7
- [x] Menu and order management → T4.1-T4.7
- [x] Payment and weather services → T6.1-T6.4
- [x] Async kitchen processing with Semaphore and TaskGroup → T6.3-T6.4
- [x] Sales reports and JSON output → T8.4, T9.4

### Key Design Decisions Preserved in Tasks
- FastAPI WebSockets for live updates (T7.5)
- PostgreSQL-backed FIFO kitchen queue (T6.3)
- Maximum two simultaneously preparing orders (T6.3)
- Dedicated Weather API via `WEATHER_URL` env var (T7.4)
- Google Maps Platform for distance calculation (T8.5)
- WhatsApp/SMS notifications out of V1 scope (T8.5, noted as 400 if requested)
- PDF/Excel exports optional with JSON fallback (T8.4)

### Unresolved Issues / Assumptions (Carried from Design Review)
1. **Weather API provider** not selected (T7.4 — configurable via `WEATHER_URL` env var)
2. **Google Maps integration approach** not detailed (T8.5 — static calculation or API call)
3. **Notification providers** not selected (T8.5 — in-app only for V1; WhatsApp/SMS rejected with 400)
4. **Report generation libraries** not selected (T8.4 — JSON fallback if weasyprint/openpyxl unavailable in Build)
5. **WebSocket library** not decided (socket.io vs native — T7.5, implementation choice in Build phase)
6. **FIFO queue mechanism** (database ORDER BY + SELECT FOR UPDATE vs Redis — T6.3, design choice in Build)
7. **Customer review system** design (not separate milestone; may integrate with support tickets)
8. **Backup strategy** (documented in T9.9; infrastructure choice in Build phase)

### Milestone Flow Verification
The sequential milestone order follows the approved workflow:
**Spec → Review → Design → Review → Tasks → Build → Validate**

Each milestone builds on previous ones, with dependencies explicitly listed. No milestone introduces unapproved features. All work preserves the existing `dhaba-starter` CLI project unchanged.

### Historical build approval request
**Approval requested:** Proceed with **Build Phase** after Tasks review approval.

The Tasks phase will complete all T1.1-T9.9 tasks, after which the Build phase begins implementation. No coding has begun yet — `docs/tasks.md` is a planning document with descriptions and validation criteria only. Actual implementation begins in Build phase with all design documentation (`docs/architecture.md`, `docs/database.md`, `docs/api-design.md`) and task breakdowns approved and ready.

**Please confirm approval to proceed to Build Phase, or request adjustments to any tasks, milestones, or unresolved issues.**

</details>
