# Dhaba Express V1 release acceptance

**NOT READY FOR DEPLOYMENT.** The live Neon migration succeeded. PostgreSQL concurrency, a scheduled backup and isolated restore drill, TCP WebSocket validation, and interactive browser acceptance remain release gates. This report was updated on 2026-12-27 for reduced-scope deployment preparation.

## Reduced-scope launch preparation

Maps-based delivery (including distance validation and delivery fees) and weather estimates are deferred for the initial launch. The approved `docs/spec.md` is unchanged. `DELIVERY_ENABLED` and `WEATHER_ESTIMATES_ENABLED` default to false. A public API capability response drives the storefront; if it cannot load, checkout remains pickup-only. The backend rejects delivery before provider access or fee calculation. Disabled weather makes no provider request and tracking reports no weather ETA. Preparation and ETA labels identify times as estimates. The three launch-deferred task IDs are T7.2, T7.3 and T7.4; they are not counted VERIFIED. See [deployment configuration](deployment.md).

The reduced-scope changes were validated locally: backend **78 passed, 0 failed, 6 skipped**, frontend **5 passed**, ESLint passed, `tsc --noEmit` passed, and `npm run build` passed with the workspace worker settings documented below. These are local checks, not PostgreSQL or browser acceptance.

## Reduced-launch status classification

| Classification | Scope | Current evidence / remaining action |
|---|---|---|
| VERIFIED | 37 existing task IDs | Prior evidence is retained in `docs/tasks.md`; local reduced-scope regression/build evidence is recorded below. This is not a statement that deployment gates passed. |
| PARTIAL | 23 task IDs, including T6.4 | PostgreSQL concurrency, browser acceptance and other listed acceptance gates remain incomplete. |
| DEFERRED | T7.2, T7.3, T7.4 | Delivery distance/fees and weather estimates. Both flags default off; pickup remains available. |
| BLOCKED | Production release gates | Isolated Neon test credentials after credential rotation, real PostgreSQL concurrency, tested backup/recovery and retention, locked TCP WebSocket dependency access, and interactive browser acceptance. |

## Neon integration

- The backend accepts Neon console connection strings with psycopg and enforces encrypted Neon connections. Use Neon's pooled URL for runtime traffic and a separate direct URL for Alembic. Direct runtime connections use a bounded application pool with pre-ping. Backups and restores use direct URLs.
- The test runner accepts a separate direct Neon credential in ignored `backend/.env.neon-test` or `DHABA_TEST_DATABASE_URL`. It refuses deployment endpoints, routing overrides, and non-test database names. Before creating a schema, it verifies client TLS, the actual database name and an empty public schema. Upgrade, downgrade and cleanup apply only to the generated schema. `--require-neon` fails when no credential is configured.
- The user supplied a pooled URL for `neondb`. The guarded PostgreSQL test command rejected it before running any test because it is pooled and not an isolated `_test` database. For the user-directed live database work, the direct endpoint was derived in process; a read-only check confirmed the target was empty before migration, and the direct client reported TLS active. No Neon project was created. The live migration/catalog counts are now recorded below; receipt races, kitchen concurrency and PostgreSQL transaction tests remain unverified.

## Task results

[The task checklist](tasks.md) records evidence and blockers for every task ID. Counts are by task, with no weighting for task size or risk.

| Result | Tasks |
|---|---:|
| VERIFIED | 37 |
| PARTIAL | 23 |
| DEFERRED | 3 |
| OPEN | 0 |
| Total | 63 |

The approved T6.4 workflow is implemented and passed local API and ASGI validation. The live schema migration succeeded, but T6.4 stays partial pending concurrent receipt tests on an isolated PostgreSQL database and interactive staff acceptance. [Kitchen workflow decision](kitchen-workflow-decision.md) · [Task T6.4](tasks.md)

### Execution checklist for the 23 partial tasks

Every row remains pending until its stated release evidence is recorded. The classification shows the primary blocker or the gap addressed in this pass.

| Task | Classification | Work checked and remaining acceptance |
|---|---|---|
| T1.3 | Environment blocker | FastAPI and the lockfile validate locally. Install the locked transport and start against PostgreSQL. |
| T1.6 | Environment blocker | Both processes served local HTTP. Repeat startup and health checks with the migrated PostgreSQL database. |
| T2.4 | Environment blocker | Local rollback and stock regression pass. Execute with PostgreSQL and verify transaction behavior under simultaneous requests. |
| T2.5 | Environment blocker | Repeated SQLite seed and checkout pass. Seed twice and verify counts and stock in the migrated PostgreSQL environment. |
| T2.6 | Tests missing and environment blocker | Reconciled documented schema details with the models. Extended the catalog round trip to compare nullability, primary keys, foreign keys and check names before and after the migration. Execute it against the isolated database and review types and indexes. |
| T3.7 | Acceptance evidence missing | API auth and frontend session retry tests pass. Capture browser registration, sign-in, refresh, logout, and re-entry denial. |
| T4.2 | External permission blocker | Local quote and customized checkout pass. Supply live delivery provider access, run PostgreSQL contention, and accept checkout in the browser. |
| T4.4 | PostgreSQL validation missing | Local cancellation and stock outcomes pass. Test duplicate cancellation on isolated PostgreSQL; physical cash reimbursement follows the separate restaurant procedure and is not an API refund feature. |
| T4.7 | Acceptance evidence missing | API order workflow and route serving pass. Exercise order edit, cancellation, tracking, and history in a browser on the isolated database. |
| T5.3 | Environment blocker | The multi-ingredient rollback regression passes locally. Execute PostgreSQL contention and rerun rollback with PostgreSQL. |
| T5.5 | Environment blocker | Early and late restoration decisions pass locally. Confirm simultaneous cancellation returns one restoration on PostgreSQL. |
| T5.7 | Acceptance evidence missing | Local recipe, checkout and alert tests pass. Verify the stock lifecycle through the admin UI with PostgreSQL. |
| T6.3 | Environment blocker | Sequential FIFO and two-stove behavior pass. Execute concurrent PostgreSQL kitchen claims. |
| T6.4 | Environment blocker and acceptance evidence missing | Local staff workflow, audit, notifications and replay pass. Execute both PostgreSQL receipt races and accept staff journeys in a real browser. |
| T6.6 | Acceptance evidence missing | HTTP and ASGI cash and kitchen flows pass. Complete browser and multi-worker tests. |
| T7.5 | External permission blocker | ASGI ownership, updates and transient close pass. Obtain the locked wheel through an approved package source and run TCP/WSS checks. |
| T7.6 | Implementation gap addressed | Tracking now retries transient API failures and stops after authorization denial. Execute browser reconnection and live delivery-ETA acceptance. |
| T7.7 | External permission blocker | Controlled distance, weather and status cases pass. Verify live providers and browser tracking over WSS. |
| T8.7 | Implementation gap addressed | Delivery quotes reject invalid provider status and distance values. Supply an approved Maps project key and confirm real routes and radius limits. |
| T8.8 | Acceptance evidence missing | Admin API regressions and route smoke pass. Validate real browser controls, report downloads and isolated recovery. |
| T9.3 | Environment blocker | Inventory and recipe regressions pass locally. Execute the real PostgreSQL inventory race and cancellation suite. |
| T9.4 | Acceptance evidence missing | Local order and payment regressions pass. Execute PostgreSQL receipt races and interactive payment scenarios. |
| T9.5 | Acceptance evidence missing | Local FIFO, timer, weather and ASGI tests pass. Execute PostgreSQL races, TCP WebSockets and live delivery cases. |
| T9.6 | Implementation and test gaps addressed | Added response and cache protections, cash reconciliation throttling, session boundary tests, and a sweep of documented admin operations. Verify deployment headers, shared limits and recovery in staging. |
| T9.8 | Acceptance evidence missing | Production route and isolated HTTP smoke pass. Run and record customer, kitchen and admin journeys in a real browser. |
| T9.9 | External permission blocker | Local safeguards and exact runbooks are available. Verify the scheduler, retention, live recovery, TLS/WSS and deployment settings with authorized access. |

## Fixes in this validation pass

- Expired requests retain their original session identity. Signing in as another account while a request or refresh is in flight cannot replay the write or install the old session's token. Four frontend tests cover session boundaries, shared renewal and tracking error handling using the existing dependencies.
- FastAPI and Next.js now send response security headers. Token endpoints and authenticated API responses use `Cache-Control: no-store`. Cash reconciliation and verification share the sensitive-write limit. An API test checks customer denial across the documented administrator routes. [OWASP HTTP headers guidance](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html)
- Delivery quotes reject failed route results and invalid meter values. Tracking retries recoverable HTTP errors, clears the displayed snapshot on terminal errors and receives a clean `1011` closure on an unexpected database outage. Provider and ASGI regressions cover these cases.
- Retested existing backup catalog, routing override and archive integrity safeguards. Expanded the PostgreSQL catalog round trip while retaining every existing assertion and test.

## Validation results

| Check | Evidence | Remaining gate |
|---|---|---|
| Backend | **78 passed, 0 failed, 6 skipped** in the 2026-12-27 local SQLite-only regression (`.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs --tb=short`). This includes four reduced-scope flag regressions. The ignored Neon file was temporarily moved aside for the run and restored. Skips: four PostgreSQL cases, backup recovery requiring two PostgreSQL databases/private storage, and TCP WebSocket because `wsproto` is absent. Python `compileall` and app import passed with an explicit local SQLite URL and `PYTHONPATH=src` (38 routes). An earlier invocation with the pooled file present produced 78 setup errors, all before test bodies. | Run the complete suite only against a separately provisioned isolated Neon test database. |
| PostgreSQL connectivity | The live Neon migration from 2026-12-26 remains recorded. No database connection was made during this 2026-12-27 pass because the earlier credential must be rotated first. | Rotate the exposed credential and provide a direct isolated `dhaba_test` URL. Do not use `neondb` for tests. |
| Alembic | A live direct-connection upgrade from base to `7e25d2714bf0` succeeded across five revisions on 2026-12-26. Read-only verification found revision `7e25d2714bf0`, 16 public tables, 16 foreign keys and 54 indexes. | No live downgrade or upgrade/downgrade round trip was run, to avoid removing the live schema. Detailed catalog comparison remains open. |
| PostgreSQL concurrency | No inventory, receipt or kitchen concurrency tests were run against the live database. The SQLite suite does not exercise PostgreSQL row locks. | Verify contention, cancellations, worker claims, identical/conflicting receipts and rollback against an isolated Neon test database. |
| Cash and kitchen | API regressions and the FastAPI HTTP run verified automatic confirmation, advance-cash holds, FIFO among eligible orders, two-stove capacity, staff transitions, pickup, receipt replay, and inbox and audit entries. SQLite tests also cover delivery handoff and estimate expiry while an order remains Preparing. | Verify concurrent claims and receipts on PostgreSQL and complete interactive acceptance. |
| Backup and recovery | Local backup safeguards passed in the backend regression. The live recovery drill is skipped. The Task Scheduler query was denied, and `pg_dump`, `pg_restore` and `psql` are absent from PATH. | Authorized scheduler/archive access and PostgreSQL client utilities are required for an isolated archive and restore drill. |
| Frontend checks | On 2026-12-27, **5 tests passed** (including production API URL fail-closed behavior), ESLint passed, `npx tsc --noEmit` passed and the production build passed after disabling telemetry and redirecting `APPDATA` into the workspace. The first build attempt failed writing Next.js telemetry to the user profile. | Browser interaction and staging acceptance remain open. |
| HTTP smoke | Production Next.js served **13 of 13** routes with the expected headers. A separate FastAPI process on a newly seeded disposable SQLite file passed the cash and kitchen HTTP workflow. WebSockets were disabled for this HTTP run. | Browser interaction and PostgreSQL validation remain separate checks. |
| WebSockets | ASGI customer isolation, staff updates, reconnect and failure handling pass. `uv lock --check --offline` passes. One install attempt for locked `wsproto==1.3.2`, pinned by its lockfile hash, failed because the configured proxy refused its TCP connection. No TCP test ran. | Approved registry connectivity or the exact lockfile-verified wheel is required; then run TCP and staging WSS checks. |
| Browser | Chrome and Edge are installed. A fresh-profile headless Chrome launch exited `-36863` with Access Denied. No browser automation tool is available in this workspace. | Customer, kitchen and cash/admin journeys did not execute. An authorized interactive desktop/browser process is required. |
| External integrations | Controlled provider responses verify Maps distance/fees and rain/dry/fallback estimates. One live request to the configured Open-Meteo endpoint failed with `ConnectError`; the application returned its specified 30-minute fallback. No Maps API key is configured, so no live route was tested. | Approved network access for live weather and a configured Maps key/project are needed for provider acceptance. |
| Legacy CLI | Collection reproduced three independent import errors in the services, kitchen and app modules. They all trace to the original `retry` decorator raising `NotImplementedError` at `dhaba/decorators.py:29` while importing the decorated payment service. 22 other cases were discovered. | No legacy case is counted as a web test. The CLI source was preserved. |

## Feature evidence

- **Customer:** profile, menu, checkout, cash method selection, paginated history, tracking, pre-preparation quantity/portion/customization changes, early stock restoration, completed-order reviews, public reviews and owned support and inbox pages.
- **Kitchen:** queued and active orders, visible advance-cash holds, FIFO among eligible orders, two-stove capacity, staff-confirmed preparation and readiness, elapsed cooking reminders, and audited cash receipt and reconciliation for authorized staff.
- **Admin:** category, dish and customization controls, ingredient creation and editing, stock adjustment and recipe replacement, customer and staff access controls, delivery zones, order and cash handling, support replies, moderation, notifications, JSON analytics, PDF and Excel exports, audit history, backup listing/creation and guarded recovery. Admin pages compile and serve locally. Tests exercised the API workflows in SQLite and controlled-provider requests.
- **Reports:** JSON, PDF and XLSX share the same completed-order totals, trends, best sellers, ingredient consumption, inventory and cash data. The lightweight PDF renderer uses a standard Western font. Excel keeps Unicode text. Browser/office compatibility was not visually checked.

## Security and outstanding defects

- JWTs now require intended issuer, audience, purpose, expiry and subject. Requests load the active account and its current permissions; customer identifiers cannot be used to read another customer's reviews, order notifications or order state. Existing tokens issued before the issuer/audience change require a fresh sign-in after upgrade.
- Argon2, access-versus-refresh token purpose, account deactivation, customer isolation, admin denial, response headers, cache directives, and rate limiting have local regression coverage. Default rate storage is process-local. Verify a shared deployment rate store before using multiple backend workers. The client stores access and refresh tokens in local storage, and tested renewal stays within the initiating session. Server-side token revocation and rotation were not validated.
- No local Python advisory scanner (`pip-audit` or `safety`) is installed. An online dependency advisory scan was not run because package registry access is blocked; dependency vulnerability status remains unverified.
- Database URL configuration is explicit. Local secrets are ignored by Git. Database errors returned to clients are sanitized. Do not include provider keys, bearer tokens, backup archives or database passwords in deployment logs.
- The recovery operation uses only trusted local archives, a configured empty destination ending in `_restore_test`, and an administrator-checked API or designated operator CLI. Source database names and nonempty targets are rejected. Confirm encryption, filesystem access, least-privilege database roles, recovery alarms and archive retention in deployment. PostgreSQL archives can execute statements from the source database when restored. [PostgreSQL restore guidance](https://www.postgresql.org/docs/current/app-pgrestore.html)
- Historical records without usable ingredient snapshots need operator reconciliation before early cancellation or some edits. The cancellation response now records the stock outcome and reports zero automatic cash movement. Any physical cash reimbursement for a cancelled paid order follows the restaurant's separate procedure; the V1 API does not issue refunds. Fresh demo seeds use matching stock and recipe units. Existing data needs operator review before any unit change, which the API only permits with zero stock, a zero threshold and no recipe references. [Quality audit](final-quality-audit.md)
- The cash confirmation and preparation rules now follow the approved specification. WebSocket query-token compatibility remains opt-in. API status snapshots may coalesce rapid intermediate changes. On staging, verify WebSocket TLS, origin policy, cleanup and proxy redaction. [OWASP WebSocket guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)

## Commands and remaining checks

| Dependency or permission | Next action |
|---|---|
| Neon test database | Rotate the previously exposed Neon password, then place a direct URL for the isolated `dhaba_test` database in `backend/.env.neon-test`. Do not use the live `neondb` database. For recovery, use separate empty source and restore databases. [Neon setup](release-runbook.md#neon-postgresql-setup) |
| Task Scheduler and backup inventory | Current access was denied. An operator with read permission must record the daily trigger, last successful run, retention policy and archive evidence. PostgreSQL client utilities are also required. [Recovery drill](release-runbook.md#daily-backup-and-isolated-recovery) |
| Package registry | The configured proxy refused the exact lockfile-pinned wheel URL. Restore approved registry connectivity or provide that exact wheel through the approved dependency process; verify its hash before installation. [Dependency validation](release-runbook.md#validation-commands) |
| Browser and live delivery providers | Provide an authorized interactive desktop/browser process and staging Maps/weather credentials. Run the customer, kitchen and administrator checklist. [Browser acceptance](release-runbook.md#manual-browser-acceptance) |

The local regression commands ran from `backend/` with its existing virtual environment. Setting the temporary directory kept generated test files inside the project.

```powershell
$qaTemp = Join-Path (Get-Location) '.venv'
$env:TEMP = $qaTemp
$env:TMP = $qaTemp
& .venv/Scripts/python.exe -m pytest -p no:cacheprovider -q -rs --tb=short
& .venv/Scripts/python.exe -m pytest -p no:cacheprovider -q -rs --tb=short tests/test_backup_recovery.py tests/test_release_workflows.py -k 'backup or restore or archive'
& .venv/Scripts/python.exe -m pytest -p no:cacheprovider -q -rs tests/test_socket_transport.py
```

The isolated HTTP run initialized the ORM schema and demo data in a new SQLite file. It used `python -m uvicorn dhaba.backend.main:app --loop dhaba.backend.core.event_loop:selector_loop --ws none --host 127.0.0.1 --port 8000` and `node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3000`. Frontend checks used `npm.cmd test`, `npm.cmd run lint` and `npm.cmd run build`, with `NEXT_TELEMETRY_DISABLED=1`, `DHABA_BUILD_WORKER_THREADS=1`, and `APPDATA` set to the frontend `node_modules` directory for the build. `npm test` runs the suite in process because the test runner's worker spawn returned `EPERM` in this workspace.

On 2026-12-26, after the user requested live Neon work without tests, a direct TLS connection to the user-provided Neon database was used for migration only. Before DDL, read-only queries confirmed `neondb` had zero public tables and no `alembic_version`. `alembic upgrade head` succeeded through five revisions ending at `7e25d2714bf0`. Follow-up read-only queries confirmed the revision, 16 public tables, 16 foreign keys, 54 indexes, and client TLS. No downgrade, application seed, concurrency test, backup, or test-suite operation was run against that live database. The guarded PostgreSQL test attempt using the pooled URL stopped with four setup errors before any test body or database mutation.

`python -m alembic heads`, `python -m alembic upgrade head --sql` and `python -m alembic downgrade head:base --sql` passed with placeholder Neon URLs. The same offline upgrade refused to use a pooled URL without `DATABASE_MIGRATION_URL`. No PostgreSQL session was opened during the offline checks.

Use the [release runbook](release-runbook.md) to configure the separate runtime, migration, and test connections, run the guarded backup recovery drill, and execute the browser checklist. From `F:\day-21\dhaba-express-web\backend`, run the following after configuring the ignored test file:

```powershell
uv run --no-sync pytest -p no:cacheprovider --require-neon -q -rP -m postgresql tests/test_postgresql.py
uv run --no-sync pytest -p no:cacheprovider --require-neon -q -rs
uv run --no-sync pytest -p no:cacheprovider -q -rs tests/test_socket_transport.py
```

Use `npm run lint` and `npm run build` from `frontend/` with the backend URL configured. Complete recovery and browser checks against disposable databases before staging approval. Live provider testing, deployment acceptance and security review remain prerequisites to releasing customer traffic.

During this pass, `main` and the local `origin/main` tracking reference advanced to `57f2f1e` outside this work. `master` remains at `2456fc1`. Remaining changes are uncommitted. This work did not create a commit, push a branch, or change system services or security settings.

On 2026-12-27, `main` remained at `57f2f1e` and `master` at `2456fc1`. No commit, push, reset, or branch operation was performed in this pass. The original `dhaba-starter` project was not accessed for changes.

## Final Vercel backup and regression update — 2026-12-27

The local regression was rerun after hiding the ignored Neon test file for the duration of the SQLite suite, then restoring that file without reading or logging its contents:

- Backend: **78 passed, 0 failed, 6 skipped**. The four PostgreSQL tests require an authorized isolated Neon database. Backup recovery requires two dedicated PostgreSQL databases and private backup storage. TCP WebSocket requires the locked `wsproto` transport. No real PostgreSQL, backup/restore, or TCP WebSocket test ran.
- Frontend: `npm test` **5 passed**; `npm run lint` passed; `npx tsc --noEmit` passed; `npm run build` passed.
- Not executed: Vercel CLI/platform routing, real PostgreSQL concurrency, WSS deployment, backup creation and restore, retention, and interactive browser journeys. No deployment occurred.

Backup architecture remains BLOCKED: only a design is documented (Schedule → Queue → Daemon → private Blob). The project does not yet contain a durable Queue/Daemon/Blob integration or durable backup operation ledger. The current file-based backup and restore routes are not safe to treat as Vercel-persistent. A real isolated recovery drill is required before production. Vercel platform documentation: [Queues](https://vercel.com/docs/queues), [Daemons](https://vercel.com/docs/daemons), [Schedules](https://vercel.com/docs/schedules), [private Blob](https://vercel.com/docs/vercel-blob/private-storage), and [Blob security](https://vercel.com/docs/vercel-blob/security).


## Vercel readiness review ? 2026-12-27

The repository now contains a Vercel Services config with a Next.js frontend, FastAPI Python service, API-host rewrite and 300-second Function duration, plus a Python 3.12 entrypoint wrapper. The source architecture is compatible in principle: Vercel supports FastAPI/ASGI and WebSockets; kitchen state is PostgreSQL-backed, and the client already reconnects after Function-duration closes. Neon TLS handling and pooled runtime configuration already exist.

The Vercel CLI is not installed here, so `vercel dev --local` and platform build/routing validation were not executed. Vercel Services are Beta. Production domain routing, preview isolation and real TCP/WSS remain unverified. Existing backup code relies on ephemeral local storage and `pg_dump`/`pg_restore` binaries not guaranteed in the Python runtime. A Vercel Schedule + Queue + Daemon + private Blob architecture is proposed in `docs/deployment.md`, but no backup migration was implemented and no recovery drill passed. The deployment remains **NOT READY**.

## Final completion audit addendum — 2026-12-27

A fresh local validation was run from the `dhaba-express-web` checkout. The first bare pytest invocation let the fixture auto-read the ignored `backend/.env.neon-test` file; its configured URL was rejected by the safety guard because it uses a pooled Neon endpoint. The guard failed before creating an engine or schema. To keep this run SQLite-only without reading or changing the secret file, pytest was invoked in-process after setting `DHABA_TEST_DATABASE_URL` to an empty value in Python. The test URL was not moved, edited or printed.
The exact successful command from `backend/` was:

```powershell
$qaTemp = Join-Path (Get-Location) ".venv"
$env:TEMP = $qaTemp
$env:TMP = $qaTemp
& .venv/Scripts/python.exe -c "import os, pytest; os.environ['DHABA_TEST_DATABASE_URL']=''; raise SystemExit(pytest.main(['-p','no:cacheprovider','-q','-rs','--tb=short']))"
```


- Backend SQLite regression: **78 passed, 0 failed, 6 skipped**. Skips: four PostgreSQL cases (no valid direct isolated test URL), one real backup/restore test (dedicated PostgreSQL databases and private storage unavailable), one TCP WebSocket test (`wsproto` not installed).
- Frontend: **5 tests passed**; ESLint passed; `npx next typegen` followed by `npx tsc --noEmit` passed; production build passed and emitted 17 route entries.
- The task rows were recounted: **34 VERIFIED, 26 PARTIAL, 3 DEFERRED, 0 OPEN**. The previous 37/23 summary was inconsistent with the 63 individual task rows and has been corrected in `docs/tasks.md`.
- The project checkout is `F:\day-21\dhaba-express-web`. After the root checkout push to GitHub, this child checkout is four commits ahead and one behind its `origin/main` tracking reference. Its latest local UI commit is not on remote `main`; the two repository roots must be reconciled without force-pushing before publication.

These checks do not establish live Neon concurrency, backup recovery, TCP/WSS operation, browser acceptance, or production Vercel readiness.

## Remote integration and production probes — 2026-12-27

The child checkout fetched `origin/main` at `ca3d254` and merged it locally using a normal non-fast-forward merge, preserving the four local UI commits and the remote root commit. The remote catalog, operations, kitchen cash, and footer changes are included. The cash page's unsupported emoji icon identifiers were changed to the existing named `cash` and `lock` icons. Following this correction, `npm test` passed all five tests, ESLint passed, TypeScript passed, and `npm run build` passed with 17 route entries.

Production probes were attempted for the supplied frontend and backend URLs, including backend root, health and docs. The web access tool could not open the URLs. Direct `curl.exe` calls with proxy bypass returned HTTP 000 because Windows Schannel reported `SEC_E_NO_CREDENTIALS`. No production HTTP/API/CORS/Neon conclusion can be made from those attempts. No browser journey was run. The separate `_test` Neon URL is still required for real migration and concurrency tests; the existing ignored URL fails the direct-connection safety preflight. TCP WebSocket, durable backup/restore, interactive staff/customer acceptance and Vercel project-root validation remain blockers.
