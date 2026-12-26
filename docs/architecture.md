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
| **Kitchen Dashboard** | - View waiting orders (FIFO queue)<br>- Update order preparation status (preparing → cooked → ready)<br>- View max 2 simultaneous preparing orders<br>- Order status prioritization|

### 2.2 Backend (FastAPI + SQLAlchemy + PostgreSQL)

| Component | Responsibility |
|---|---|
| **Authentication & Authorization** | - JWT-based authentication<br>- Argon2 password hashing<br>- Role-based access control (RBAC): customer / admin / kitchen_staff<br>- Middleware: verify token, check role permissions|
| **API Layer** | - RESTful endpoints for all customer/admin/kitchen operations<br>- Request validation via Pydantic<br>- Error handling with consistent error format|
| **Database Layer** | - SQLAlchemy ORM models + migrations<br>- Connection pooling via async engine<br>- Transaction management (commit on success, rollback on error)<br>- Audit logging for important actions|
| **Kitchen Processing** | - Async order processing with `asyncio.Semaphore` (max 2 simultaneous preparing)<br>- FIFO queue enforcement<br>- TaskGroup for concurrent delivery_minutes + process_order tasks<br>- Failure isolation (one order failure does not stop others)<br>- Status transitions: placed → confirmed → waiting → preparing → cooked → ready → out_for_delivery → delivered / picked_up / cancelled / rejected|
| **Inventory Management** | - Ingredient stock tracking<br>- Recipe-based ingredient deduction (portion sizes + customizations)<br>- Low-stock alerts (configurable thresholds)<br>- Transactional stock deduction/restoration|
| **Payment Processing** | - Cash payment methods only (V1)<br>- Advance cash deposit at restaurant<br>- Cash on delivery<br>- Cash at pickup counter<br>- Payment status: Pending → Verified → Paid<br>- Admin/authorized staff verification|
| **Weather Integration** | - Dedicated weather API (configurable via WEATHER_URL env var)<br>- Rain detection → 50-min estimate<br>- No rain → 30-min estimate<br>- API unavailable → 30-min default + warning log<br>- Weather failure must never stop order processing|
| **Live Order Tracking** | - WebSocket connections per customer order<br>- Automatic status updates (no manual refresh)<br>- Persisted status in database<br>- Reconnecting customers receive latest status|
| **Notification Service** | - In-app notifications<br>- Email notifications<br>- WhatsApp notifications<br>- SMS notifications<br>- Event-driven (non-blocking order processing)|
| **Report Generation** | - Build reports from orders (revenue, best-sellers, ingredient consumption)<br>- Export to PDF & Excel<br>- Historical tax preservation<br>- Daily revenue aggregation|

---

## 3. Data Flow Summary

1. **Customer flow**: Register/Login → Browse Menu → Add to Cart (with customizations/portions) → Checkout → Payment Verification → Order Confirmed → Kitchen Queue → Preparation → Status Updates → Delivery/Pickup → Order Completed → Review (if applicable) → Notification

2. **Admin flow**: Login → Manage Menu/Ingredients/Taxes/Orders/Staff → Generate Reports → Configure Delivery/Backup → Moderate Reviews/Tickets

3. **Kitchen flow**: Receive "waiting" orders (FIFO) → Limit 2 simultaneous "preparing" → Update status → "cooked" → "ready" → "out_for_delivery" or "picked_up" → "delivered"/"completed"

4. **Inventory flow**: When order confirmed → Deduct ingredients transactionally (based on recipes, portion sizes, customizations) → If insufficient → Reject order + notify customer → Cancel before preparation → Restore ingredients → Cancel after preparation → No automatic restoration

---

## 4. Technology Stack Mapping

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend** | Next.js 14 + TypeScript | React framework with SSR/SSG<br>Type-safe development<br>Modern page routing (app router)|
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
- No real money movement (pretend cash payments only)
- No customer-facing delivery routing (map is for distance calculation only)
- No multi-language support (V1 English-only)
- No mobile native apps (web-responsive only)