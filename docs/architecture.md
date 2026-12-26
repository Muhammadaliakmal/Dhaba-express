# Dhaba Express V1 — System Architecture

## 1. Overview
Dhaba Express is a full-stack restaurant ordering and management web application built with **Next.js + TypeScript + Tailwind CSS** (frontend) and **Python + FastAPI + SQLAlchemy + PostgreSQL** (backend). The system supports three user roles with distinct responsibilities: **Customer**, **Admin**, and **Kitchen Staff**.

The approved development workflow is: **Spec → Review → Design → Review → Tasks → Build → Validate**.

---

## 2. Component Responsibilities

### 2.1 Frontend (Next.js + TypeScript + Tailwind CSS)

| Component | Responsibility |
|---|---|
| **Customer Website** | - User registration & login<br>- Menu browsing with categories & customizations<br>- Cart management (add/remove items, portion sizes, extras)<br>- Checkout with tax, delivery fee calculation<br>- Order placement & payment (cash only)<br>- Live order tracking via WebSockets<br>- Support ticket submission & status view<br>- Customer profile & order history|
| **Admin Dashboard** | - Menu management (CRUD on food items, categories, customizations)<br>- Ingredient & recipe management<br>- Order management (view, accept, reject, cancel)<br>- Staff account creation/deactivation<br>- Tax configuration<br>- Delivery zone configuration<br>- Reports & analytics export (PDF/Excel)<br>- Database backup & restore<br>- Support ticket management & moderation<br>- Customer & staff user management|
| **Kitchen Dashboard** | - View FIFO waiting orders and advance-cash holds<br>- Record preparing → cooked → ready<br>- View the two-stove limit and estimated cooking reminders |

### 2.2 Backend (FastAPI + SQLAlchemy + PostgreSQL)

| Component | Responsibility |
|---|---|
| **Authentication & Authorization** | - JWT-based authentication<br>- Argon2 password hashing<br>- Role-based access control (RBAC): customer / admin / kitchen_staff<br>- Authenticated responses bypass HTTP storage<br>- The browser retries expired-token requests only within the session that initiated the request |
| **API Layer** | - RESTful endpoints for all customer/admin/kitchen operations<br>- Request validation via Pydantic<br>- Error handling with consistent error format|
| **Database Layer** | - SQLAlchemy and psycopg over TLS to Neon PostgreSQL<br>- Neon handles pooling for pooled endpoints; the app maintains a bounded pool for direct runtime connections<br>- Alembic migrations and test schemas use a direct connection<br>- Commit on request success, roll back on error, and release the session<br>- Audit logging for important actions |
| **Kitchen Processing** | - PostgreSQL transaction lock serializes preparation starts across workers, with FIFO among eligible orders and at most two `preparing` orders<br>- Preparation eligibility requires verified advance cash when applicable<br>- Kitchen staff or administrators record cooking progress and readiness; administrators record dispatch and handoff<br>- Estimates and reminders are read-only<br>- Order transitions, staff audit records and customer notifications share a transaction |
| **Inventory Management** | - Ingredient stock tracking<br>- Recipe-based ingredient deduction (portion sizes + customizations)<br>- Low-stock alerts (configurable thresholds)<br>- Transactional stock deduction/restoration|
| **Payment Processing** | - Advance cash deposit, cash on delivery and cash at pickup<br>- Separate Pending, Verified and Paid states<br>- An order row lock serializes receipt verification, reconciliation, preparation start and order edits<br>- One payment per order with a recording actor, actual receipt time and recorded or reconciled status<br>- Admin or delegated cash operator records cash and may reconcile a missing earlier receipt |
| **Weather Integration** | - Dedicated weather API behind the default-off `WEATHER_ESTIMATES_ENABLED` launch flag<br>- When enabled: rain detection → 50-min estimate; no rain → 30-min estimate; unavailable provider → 30-min fallback and warning<br>- When disabled: no provider request and no delivery estimate<br>- Weather failure must never stop order processing|
| **Reduced-scope launch controls** | - Provider-dependent delivery and weather estimates default off and are independently configurable<br>- A public capability endpoint lets the storefront hide unavailable delivery<br>- Disabled features do not contact external providers or compute delivery fees<br>- Full V1 behavior remains available after provider validation and explicit configuration |
| **Live Order Tracking** | - Order-owner WebSocket with current-account authorization<br>- Reconnects receive the latest committed status<br>- The browser retries transient tracking failures with backoff<br>- Authorization denials end the retry and clear the displayed snapshot |
| **Notification Service** | - Durable, account-scoped in-app inbox<br>- Staff-confirmed order and cash events are committed with notifications<br>- Administrator broadcasts and persisted read state |
| **Report Generation** | - Build reports from orders (revenue, best-sellers, ingredient consumption)<br>- Export to PDF & Excel<br>- Historical tax preservation<br>- Daily revenue aggregation|
| **Backup and recovery** | - Host scheduler invokes the PostgreSQL backup CLI daily<br>- One database snapshot supplies the dump and record counts<br>- A private directory stores the dump and integrity manifest<br>- Administrator recovery validates the destination and archive before starting a single-transaction restore into an empty isolated database |

---

## 3. Data Flow Summary

1. **Customer flow**. Checkout validates and automatically confirms the order, reserves stock and creates a pending cash record. The order enters the waiting queue immediately. Advance cash verification unlocks preparation. Confirmed staff events drive tracking and notifications through handoff and review eligibility.

2. **Admin flow**: Login → Manage Menu/Ingredients/Taxes/Orders/Staff → Generate Reports → Configure Delivery/Backup → Moderate Reviews/Tickets

3. **Kitchen flow**. Staff start the first eligible order while a stove is available and record `cooked` and `ready`. An administrator records `out_for_delivery` then `delivered`, or `picked_up` for counter orders. Timers display estimates and reminders.

4. **Inventory flow**: When order confirmed → Deduct ingredients transactionally (based on recipes, portion sizes, customizations) → If insufficient → Reject order + notify customer → Cancel before preparation → Restore ingredients → Cancel after preparation → No automatic restoration

---

## 4. Technology Stack Mapping

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend** | Next.js 16.5.3 + TypeScript | React framework with SSR/SSG<br>Type-safe development<br>Modern page routing (app router)|
| **Styling** | Tailwind CSS | Utility-first CSS; responsive design; consistent theming|
| **Backend** | Python 3.11+ + FastAPI | API server; automatic OpenAPI docs; async support|
| **ORM** | SQLAlchemy 2.x | Database modeling, migrations, session management|
| **Database** | PostgreSQL (Neon) | Relational data; concurrent access; robustness|
| **Auth** | JWT + Argon2 | Stateless authentication; secure password hashing|
| **WebSockets** | FastAPI WebSocket | Real-time order status updates|
| **HTTP Client** | httpx2 | Weather API calls; payment company integration|
| **Async** | Python asyncio | Kitchen processing; concurrent tasks|
| **Deployment** | Vercel (frontend) + Python backend | Serverless frontend; flexible backend hosting|
| **Testing** | Pytest + frontend tests | Unit + integration + end-to-end tests|

---

## 5. Non-Goals (V1 Scope Boundaries)
- No OAuth or third-party authentication providers
- No electronic money movement. Authorized staff record and reconcile physical cash.
- No customer-facing delivery routing (map is for distance calculation only)
- No multi-language support (V1 English-only)
- No mobile native apps (web-responsive only)


## Vercel deployment topology

The frontend and FastAPI ASGI application are configured as separate Vercel Services in one Vercel project. The API custom hostname routes to the FastAPI service; other hosts route to Next.js to avoid collisions between page paths and existing API paths. Vercel Python 3.12 loads `backend/main.py`, which exports the existing app from `backend/src`. Neon PostgreSQL remains the sole database. Kitchen state and locks remain persisted in PostgreSQL; no resident kitchen worker is required. The existing backup implementation requires a Vercel durable-storage integration before it can run safely on ephemeral Functions. See [deployment plan](deployment.md).
