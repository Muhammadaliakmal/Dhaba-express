# Dhaba Express Dashboard Completion Report

**Release status** · Verified locally. PostgreSQL, configured backup recovery and staging acceptance are still open.

## Results by experience

| Experience | Implementation and verification | Open validation |
|---|---|---|
| Customer | Existing storefront, login, pricing, checkout, order history, tracking, support, reviews and notifications are connected to the API. The isolated suite exercised order creation and changes, stock reservations, cash, ownership and tracking. Chrome signed in as a customer, opened populated order history and confirmed that an operations dashboard was denied. | The deployed customer journey, provider-backed delivery and weather, and deployed WSS were outside the isolated verification. |
| Admin | Dedicated login and protected navigation. Live statistics, paginated orders, menu and categories, pricing and availability, extras, ingredient inventory, recipes, staff and cash permissions, customer activation, assignments, receipts and reconciliation, review moderation, support queue, sales and operational reports, backup management, and restaurant settings. Chrome opened all dashboard routes at three widths. Backend coverage includes catalog and inventory changes, staff/customer permissions, reports and exports, review moderation, support replies, and cash records. | The backup page showed the backend's unconfigured-storage response. Creating and restoring a real PostgreSQL backup and proving retention require a private backup host and isolated databases. |
| Kitchen | Role-specific login and board, persisted waiting/cooking/ready views, oldest eligible order first, advance-cash holds, two active preparations, cooked and ready actions, item extras, countdowns, and recovered state after disconnect. The API rechecks queue eligibility and capacity when an order starts. Chrome exercised real start, cooked and ready actions, the two-stove limit and reconnection. | Concurrent PostgreSQL validation requires an isolated test database with a direct connection. |
| Staff | Role-specific login, assigned work, scoped order details, cash verification and receipt recording with permission, ready-order and dispatch tasks, and task/order history. The backend verified assignment ownership, reassignment, history, revoked access and the distinction between staff work and the administrator's final fulfillment actions. Chrome assigned and completed a pickup task and recorded a receipt. | Live delivery provider and staging staff acceptance remain open. |

## Routes exercised

- **Admin** · `/admin/login`, `/admin`, `/admin/orders`, `/admin/cash`, `/admin/support` and `/admin/manage`. Management subpages cover `menu`, `availability`, `customizations`, `inventory`, `recipes`, `staff`, `customers`, `assignments`, `reviews`, `reports`, `settings`, `delivery`, `notifications`, `audit` and `backups`.
- **Kitchen** · `/kitchen/login`, `/kitchen` and `/kitchen/cash`.
- **Staff** · `/staff/login`, `/staff`, `/staff/tasks/[taskId]`, `/staff/history` and `/staff/cash`.
- **Customer browser smoke** · `/login`, `/` and `/orders`, including a direct unauthorized request to `/staff`.

## Verification evidence

- Backend regression · `pytest -p no:cacheprovider -q -rs --tb=short` passed 83 tests and skipped five. The guarded PostgreSQL test URL was set to an empty string inside the test process. The suite ran against isolated SQLite. Four PostgreSQL cases and one PostgreSQL backup/recovery drill were skipped. The local TCP WebSocket test ran.
- Frontend · `npm test` passed all five session tests. ESLint and `next build` passed, including the TypeScript check and all dashboard routes.
- Browser · Headless Chrome at 1440, 820 and 390 CSS pixels, using the built frontend and an isolated FastAPI server. All 26 dashboard content routes loaded at all three widths. The login pages were exercised in role sign-ins and access checks. The browser run checked for horizontal overflow and uncaught JavaScript errors. It exercised database-backed category creation, pricing, support replies, tax settings, review moderation, reporting, order handoff, queue state, staff assignments, and cash receipts. Category creation initially failed during API response serialization. The corrected endpoint was re-tested in the browser and covered by an API regression.
- Migration · Alembic generated the PostgreSQL upgrade SQL from `7e25d2714bf0` to `ab891fe123c1`. Live PostgreSQL execution was outside this pass. The migration adds `staff` and the operational task table while retaining existing kitchen and customer accounts.

## Open items and operational boundaries

| Item | Status |
|---|---|
| Requested dashboard routes and code actions | All requested pages are present. Local testing found no unresolved dashboard routing or role-authorization issue. |
| Final order handoff, dispatch and delivery | Administrators record the final order transition. Service staff complete assigned preparation or confirmation tasks. This follows the [approved kitchen workflow](kitchen-workflow-decision.md). |
| Restaurant configuration | Administrators can change checkout tax and delivery zones. The settings page shows the delivery and weather flags from the backend. Those flags are deployment settings. |
| PostgreSQL staging validation | A direct, isolated `_test` database is required to run real migration, concurrent kitchen, inventory and cash cases. The [release runbook](release-runbook.md) defines the test connection and guardrails. |
| Backup and restore | The UI and authorized API use the existing PostgreSQL backup service. A configured private directory, `pg_dump`, `pg_restore`, and a separate empty `_restore_test` destination are required. Durable Vercel backup infrastructure and the restore drill are still open. [Deployment configuration](deployment.md) |
| Production acceptance | The test frontend and API ran on loopback. No production data, deployment configuration, or running service was changed. Staging or production CORS, WSS, provider credentials and actual restore infrastructure were not verified. |

The root checkout contains the implementation. The previously published `main` changes were merged normally. The nested checkout and its gitlink were excluded from the dashboard commits.
