# Dhaba Express V1 — Final Completion Report

**Audit date:** 2026-12-27
**Decision:** **NOT READY FOR DEPLOYMENT**

## Completion matrix

| Feature | Existing status | Missing work / blocker | Required validation | Final status |
|---|---|---|---|---|
| Storefront, navigation and responsive presentation | Shared design implemented across all 17 built route entries | No live browser, viewport, keyboard or console acceptance. | Interactive desktop/tablet/mobile journeys | PARTIAL |
| Menu search, categories, availability and customization | API-backed menu and checkout cards; no hardcoded products | Public Food response has no image URL; no product photography. Public API does not provide popularity ranking. | Live API and real browser ordering | PARTIAL |
| Cart, server quote and pickup checkout | Existing cart and quote/create APIs remain connected | Browser journey and duplicate-submit acceptance not run. | Customer browser order through confirmation | PARTIAL |
| Authentication/session and RBAC | Argon2/JWT/RBAC regressions pass locally | Browser session, refresh and role journeys not run; live deployment config not checked. | Browser authentication/role tests | PARTIAL |
| Order history, modification, cancellation and tracking | Local API regressions and ASGI status tests pass | Live PostgreSQL and browser/WSS validation absent. | Neon and real TCP/browser tracking | PARTIAL |
| Kitchen FIFO and two-stove limit | Sequential/ASGI tests pass in SQLite | PostgreSQL concurrent claims and staff browser acceptance not run. | Isolated Neon race tests plus staff journey | PARTIAL |
| Cash verification and reconciliation | SQLite tests cover authorization, replay, conflict and audit rules | Concurrent PostgreSQL receipt race and staff acceptance not run. | Isolated Neon concurrent receipts | PARTIAL |
| Inventory and cancellation restoration | SQLite recipe/stock and rollback tests pass | PostgreSQL contention and cancellation concurrency unverified. | Isolated Neon inventory races | PARTIAL |
| Admin, support, reviews, inbox and reports | Existing API-backed modules and SQLite regressions | Interactive admin acceptance remains absent. Public review API has no customer identity. | Role-based browser journeys | PARTIAL |
| Maps, delivery fee/distance and weather | Feature flags default off; pickup remains available | Deferred reduced-scope features; live providers not validated. | Provider keys and approved delivery/weather acceptance | DEFERRED |
| PostgreSQL migrations and schema | Historical Neon migration/read-only catalog evidence recorded in prior report | No fresh isolated `dhaba_test` migration round-trip or schema/race run in this audit. | Direct TLS Neon test database ending `_test` | PARTIAL |
| WebSocket TCP/WSS | ASGI tests pass locally | Locked `wsproto` is absent; TCP and deployed WSS not tested. | Install exact approved locked dependency and test TCP/WSS | BLOCKED |
| Backup, restore and retention | Local backup safeguards exist; Vercel design is documented | Current local-filesystem flow is not durable on Vercel; no isolated restore/retention drill. | Durable private backup implementation and separate recovery drill | BLOCKED |
| Vercel deployment | Service config and entrypoint exist in project files | No Vercel platform validation, production routing, browser acceptance, PostgreSQL races or recovery drill. GitHub root/child repository trees are not reconciled. | Vercel project/Services acceptance after repository reconciliation | BLOCKED |

## Route inventory

The Next.js build generated 17 route entries: `/`, `/admin`, `/admin/manage`, `/admin/orders`, `/cart`, `/checkout`, `/kitchen`, `/kitchen/cash`, `/login`, `/notifications`, `/orders`, `/profile`, `/register`, `/reviews`, `/support`, `/tracking/[orderId]`, and `/_not-found`. All have shared visual styling or a role-specific presentation. No route was omitted from the redesign. This is implementation evidence, not proof of an interactive journey.

The homepage uses real API menu/review data and a locally stored hero image. Dish cards use an abstract fallback because the API has no product-image field. The public API lacks popularity metrics, customer identity on reviews, and verified restaurant contact details; those values were not fabricated. There is no separate confirmation route: checkout navigates to the existing tracking route after order creation.

## Task status

The 63 task rows in `docs/tasks.md` count as **34 VERIFIED, 26 PARTIAL, 3 DEFERRED, and 0 OPEN**. The prior summary incorrectly reported 37 VERIFIED and 23 PARTIAL; the row-based total is now reflected in `docs/tasks.md`.

## Validation actually executed

Backend command from `backend/` (forces an empty test URL inside Python, so the fixture does not read the ignored Neon test URL; uses SQLite):

```powershell
$qaTemp = Join-Path (Get-Location) '.venv'
$env:TEMP = $qaTemp
$env:TMP = $qaTemp
& .venv/Scripts/python.exe -c "import os, pytest; os.environ['DHABA_TEST_DATABASE_URL']=''; raise SystemExit(pytest.main(['-p','no:cacheprovider','-q','-rs','--tb=short']))"
```

Result: **78 passed, 0 failed, 6 skipped**. Four PostgreSQL tests were skipped, one backup/restore drill was skipped, and one TCP WebSocket test was skipped because `wsproto` is not installed. No live PostgreSQL test ran. A first invocation with an empty PowerShell variable caused the fixture to load the ignored test URL and reject its pooled endpoint before opening a database connection; it did not mutate Neon.

Frontend commands from `frontend/`:

```powershell
npm.cmd test
npm.cmd run lint
npx.cmd next typegen
npx.cmd tsc --noEmit
$env:NEXT_TELEMETRY_DISABLED = '1'
$env:DHABA_BUILD_WORKER_THREADS = '1'
$env:APPDATA = Join-Path (Get-Location) 'node_modules'
npm.cmd run build
```

Results: **5 frontend tests passed**, ESLint passed, type generation and TypeScript passed, production build passed with all 17 route entries. Browser acceptance, responsive viewport inspection, browser console checks and live API connectivity were not executed. The live website could not be opened from this workspace.

## Security and reliability findings

- Local tests cover Argon2, JWT intent/expiry, RBAC, account isolation, cash authorization, response headers and rate limits. They are not a substitute for staging/browser acceptance or a full external security assessment.
- The public feature configuration defaults `DELIVERY_ENABLED=false` and `WEATHER_ESTIMATES_ENABLED=false`; backend settings also default both to false. Production values were not inspected.
- The Neon test URL currently fails the project test preflight because it is a pooled endpoint; the test suite requires a direct TLS URL for the isolated `_test` database. No secret value is included in this report.
- Backup storage/restore is not Vercel-durable or drilled. Do not claim recovery readiness.
- The `wsproto` TCP transport is not installed; ASGI coverage alone does not verify TCP/WSS.

## Git and deployment source

The parent checkout published `ca3d254` while this child checkout had four local commits not on remote `main`. To preserve both histories, this checkout fetched `origin/main` and began a normal, non-fast-forward merge. It includes the remote catalog/operations changes, cash desk changes, and footer cached-year implementation. The cash desk icon identifiers were corrected from emoji to the project's named `cash` and `lock` icons after TypeScript caught unsupported values. The merge is being completed as a normal merge; no branch is reset or force-pushed.

The Vercel repository-root relationship still needs confirmation: the parent GitHub tree has a `dhaba-express-web` gitlink and its own root-level frontend/backend configuration. A successful Git push alone does not prove which tree the deployed Vercel project builds. The deployment project root and service settings must be checked in Vercel before production readiness can be claimed. `master` remains preserved at `2456fc1`; `dhaba-starter` was not modified.

## Exact remaining actions

1. Verify the Vercel project root and services against the published repository tree. Preserve both Git histories; do not force-push.
2. Configure `DHABA_TEST_DATABASE_URL` in `backend/.env.neon-test` as a **direct**, TLS-required isolated Neon database whose name ends in `_test`, not a production/deployment URL. Run the guarded migration round-trip and concurrency tests.
3. Make the approved WebSocket transport available from the existing lock without changing its version; run TCP and deployed WSS acceptance.
4. Implement and drill durable private backup, isolated restore, retention and failure handling compatible with the approved Vercel architecture.
5. Complete interactive customer, kitchen and admin journeys at desktop, tablet and mobile sizes against staging.
6. Validate Vercel Service routing, CORS, production API URL, TLS, preview isolation and runtime limits. Do not deploy until the critical blockers above pass.

## Changed files in this completion pass

- `docs/tasks.md` — corrected aggregate counts to match its 63 rows.
- `docs/release-acceptance.md` — added exact fresh regression evidence and skipped-test/environment notes.
- `docs/final-completion-report.md` — this report.
- `frontend/src/app/admin/manage/catalog.tsx` and `frontend/src/app/admin/manage/operations.tsx` — remote `main` integration.
- `frontend/src/app/kitchen/cash/page.tsx` — remote integration and supported named icon identifiers.
- `frontend/src/components/site-footer.tsx` — remote integration with build-safe cached year.
- `dhaba-express-web` — gitlink entry brought in by remote history, retained to preserve it.

The deployed endpoints could not be verified from this workspace: the web tool could not open the supplied frontend/backend URLs, and direct `curl.exe` probes failed in Windows Schannel with `SEC_E_NO_CREDENTIALS` (HTTP 000). Therefore frontend availability, backend health/docs, live CORS/API requests and Neon connectivity remain unverified here. No live customer journey was performed, no production order was created, and no production configuration was changed.

## Final integration pass — 2026-12-27

- Backend SQLite regression: **78 passed, 0 failed, 6 skipped**. Skips: four PostgreSQL integration cases, one backup/recovery drill, and one TCP WebSocket case. No real PostgreSQL test or production database operation was performed.
- Frontend `npm test`: **5 passed, 0 failed** after remote cash-page integration. Its initial type check caught unsupported emoji values in the shared icon component; those were corrected to `cash` and `lock`.
- ESLint, `npx next typegen`, `npx tsc --noEmit`, and production build passed after that correction; build emitted all 17 route entries. These are local build results, not browser acceptance.
- Production URL probes remain blocked by workspace networking/Windows TLS credential setup. Browser automation was unavailable, so customer, admin, kitchen and mobile journeys remain **not run**.
- The integration and audit changes are committed locally on `main`. The requested ordinary push was attempted once and failed before credential acquisition: Git Credential Manager's Git Bash process was denied by Windows (`CreateFileMapping`, Win32 error 5), then GitHub rejected the unauthenticated request (`No anonymous write access`). No credential was changed or exposed. The local commits remain unpublished. Even after publication, deployment readiness remains **NOT READY** until isolated PostgreSQL, TCP/WSS, backup/restore, browser and Vercel project-root checks pass.
