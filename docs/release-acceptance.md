# Dhaba Express V1 release acceptance

**NOT READY FOR DEPLOYMENT.** Live PostgreSQL migration and concurrency, a scheduled backup and isolated restore drill, TCP WebSocket validation, and interactive browser acceptance remain release gates.

## Task results

[The task checklist](tasks.md) records evidence and blockers for every task ID. Counts are by task, with no weighting for task size or risk.

| Result | Tasks |
|---|---:|
| VERIFIED | 36 |
| PARTIAL | 27 |
| OPEN | 0 |
| Total | 63 |

The approved T6.4 workflow is implemented and passed local API and ASGI validation. It stays partial pending the PostgreSQL migration and concurrent receipt test, plus interactive staff acceptance. [Kitchen workflow decision](kitchen-workflow-decision.md) · [Task T6.4](tasks.md)

### Execution checklist for the 27 partial tasks

Every row remains pending until its stated release evidence is recorded. The classification shows the primary blocker or the gap addressed in this pass.

| Task | Classification | Work checked and remaining acceptance |
|---|---|---|
| T1.3 | Environment blocker | FastAPI and the lockfile validate locally. Install the locked transport and start against PostgreSQL. |
| T1.6 | Environment blocker | Both processes served local HTTP. Repeat startup and health checks with the migrated PostgreSQL database. |
| T2.2 | Environment blocker | Offline Alembic upgrade and downgrade compile. Execute both on a disposable PostgreSQL schema. |
| T2.4 | Environment blocker | Local rollback and stock regression pass. Execute with PostgreSQL and verify transaction behavior under simultaneous requests. |
| T2.5 | Environment blocker | Repeated SQLite seed and checkout pass. Seed twice and verify counts and stock in the migrated PostgreSQL environment. |
| T2.6 | Tests missing and environment blocker | Reconciled documented schema details with the models. Extended the catalog round trip to compare nullability, primary keys, foreign keys and check names before and after the migration. Execute it against the isolated database and review types and indexes. |
| T3.7 | Acceptance evidence missing | API auth and frontend session retry tests pass. Capture browser registration, sign-in, refresh, logout, and re-entry denial. |
| T4.2 | External permission blocker | Local quote and customized checkout pass. Supply live delivery provider access, run PostgreSQL contention, and accept checkout in the browser. |
| T4.4 | Acceptance evidence missing | Stock and repeated cancellation are covered locally. Run PostgreSQL duplicate cancellation and verify the approved staff procedure for physical cash reimbursement. |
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
| Backend | **59 passed, 0 failed, 6 skipped** in the SQLite run. The skips were four PostgreSQL cases, one backup/restore drill and one TCP WebSocket test. The run covered authentication and RBAC, validation and errors, orders and inventory, payment and kitchen workflows, soft deletion, reviews, support, notifications and exports. | Run the complete backend suite against a dedicated PostgreSQL database. |
| PostgreSQL connectivity | No PostgreSQL binaries or version, registered installation, Windows service, port 5432 listener, or configured database URL were detected. Live `alembic current` returned Windows error 10061 at `127.0.0.1:5432` before authentication. | Install and start the server with authorization, or supply an isolated PostgreSQL environment. |
| Alembic | Offline PostgreSQL upgrade and downgrade SQL compiled through five revisions, including receipt metadata and the consistency constraint in `7e25d2714bf0`. | Live upgrade, downgrade and catalog checks were blocked. |
| PostgreSQL concurrency | The separate live attempt returned **4 setup errors**. The inventory race with duplicate cancellation, kitchen worker race, catalog round-trip and concurrent receipt scenarios stopped before their test bodies. | Verify concurrent inventory, cancellations, worker claims, and identical and conflicting cash receipts on PostgreSQL. |
| Cash and kitchen | API regressions and the FastAPI HTTP run verified automatic confirmation, advance-cash holds, FIFO among eligible orders, two-stove capacity, staff transitions, pickup, receipt replay, and inbox and audit entries. SQLite tests also cover delivery handoff and estimate expiry while an order remains Preparing. | Verify concurrent claims and receipts on PostgreSQL and complete interactive acceptance. |
| Backup and recovery | Both local backup safeguard tests passed in the full suite. The live recovery drill was skipped. `Get-ScheduledTask` returned Access Denied, and `schtasks /query` returned “The system cannot find the path specified.” | No PostgreSQL archive was created or restored. Verify the schedule, retention and recovery with PostgreSQL client tools and an operator who can read the scheduled task and backup inventory. |
| Frontend checks | **4 tests passed**, and ESLint and the Next.js production build passed. The frontend suite covers session boundaries and transient tracking-error handling. | Browser interaction and staging acceptance remain open. |
| HTTP smoke | Production Next.js served **13 of 13** routes with the expected headers. A separate FastAPI process on a newly seeded disposable SQLite file passed the cash and kitchen HTTP workflow. WebSockets were disabled for this HTTP run. | Browser interaction and PostgreSQL validation remain separate checks. |
| WebSockets | ASGI customer isolation, advance-cash hold clearance, staff-confirmed preparation, cancellation, reconnect and database-error handling passed. `uv lock --check --offline` passed. The configured proxy at `127.0.0.1` refused the locked wheel request to `files.pythonhosted.org:443` (curl exit 7). The dedicated TCP test was skipped because `wsproto==1.3.2` is absent. | Supply the exact verified wheel through approved access, run the TCP test and validate WSS through staging. |
| Browser | Chrome `159.0.8154.113` and Edge `159.0.4402.78` are installed. Chrome launched with a fresh profile but failed before navigation with exit code `-36863` and Access Denied (`0x5`) in Mojo IPC and Crashpad. | Customer, kitchen and cash/admin browser journeys did not execute. Use an authorized interactive desktop and the runbook checklist. |
| External integrations | Controlled provider responses verify Maps distance and delivery fees and weather rain, dry and fallback rules through the API. | Live Google Maps and weather credentials, quotas and availability remain unverified. |
| Legacy CLI | Collection reproduced three independent import errors in the services, kitchen and app modules. They all trace to the original `retry` decorator raising `NotImplementedError` at `dhaba/decorators.py:29` while importing the decorated payment service. 22 other cases were discovered. | No legacy case is counted as a web test. The CLI source was preserved. |

## Feature evidence

- **Customer:** profile, menu, checkout, cash method selection, paginated history, tracking, pre-preparation quantity/portion/customization changes, early stock restoration, completed-order reviews, public reviews and owned support and inbox pages.
- **Kitchen:** queued and active orders, visible advance-cash holds, FIFO among eligible orders, two-stove capacity, staff-confirmed preparation and readiness, elapsed cooking reminders, and audited cash receipt and reconciliation for authorized staff.
- **Admin:** category, dish and customization controls, ingredient creation and editing, stock adjustment and recipe replacement, customer and staff access controls, delivery zones, order and cash handling, support replies, moderation, notifications, JSON analytics, PDF and Excel exports, audit history, backup listing/creation and guarded recovery. Admin pages compile and serve locally. Tests exercised the API workflows in SQLite and controlled-provider requests.
- **Reports:** JSON, PDF and XLSX share the same completed-order totals, trends, best sellers, ingredient consumption, inventory and cash data. The lightweight PDF renderer uses a standard Western font. Excel keeps Unicode text. Browser/office compatibility was not visually checked.

## Security and outstanding defects

- JWTs now require intended issuer, audience, purpose, expiry and subject. Requests load the active account and its current permissions; customer identifiers cannot be used to read another customer's reviews, order notifications or order state. Existing tokens issued before the issuer/audience change require a fresh sign-in after upgrade.
- Argon2, access-versus-refresh token purpose, account deactivation, customer isolation, admin denial, response headers, cache directives, and rate limiting have local regression coverage. Default rate storage is process-local. Verify a shared deployment rate store before using multiple backend workers. The client stores access and refresh tokens in local storage, and tested renewal stays within the initiating session. Server-side token revocation and rotation were not validated.
- Database URL configuration is explicit. Local secrets are ignored by Git. Database errors returned to clients are sanitized. Do not include provider keys, bearer tokens, backup archives or database passwords in deployment logs.
- The recovery operation uses only trusted local archives, a configured empty destination ending in `_restore_test`, and an administrator-checked API or designated operator CLI. Source database names and nonempty targets are rejected. Confirm encryption, filesystem access, least-privilege database roles, recovery alarms and archive retention in deployment. PostgreSQL archives can execute statements from the source database when restored. [PostgreSQL restore guidance](https://www.postgresql.org/docs/current/app-pgrestore.html)
- Historical records without usable ingredient snapshots need operator reconciliation before early cancellation or some edits. The cancellation response now records the stock outcome and reports zero automatic cash movement. An operator still needs an approved cash-refund reconciliation procedure for cancelled paid orders. Fresh demo seeds use matching stock and recipe units. Existing data needs operator review before any unit change, which the API only permits with zero stock, a zero threshold and no recipe references. [Quality audit](final-quality-audit.md)
- The cash confirmation and preparation rules now follow the approved specification. WebSocket query-token compatibility remains opt-in. API status snapshots may coalesce rapid intermediate changes. On staging, verify WebSocket TLS, origin policy, cleanup and proxy redaction. [OWASP WebSocket guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)

## Commands and remaining checks

| Dependency or permission | Next action |
|---|---|
| PostgreSQL server and client utilities | Provide an isolated server with separate test, backup-source and restore databases and matching PostgreSQL client tools, or authorize installation and service startup on Windows. Configure credentials through the test environment. [Windows setup](release-runbook.md#postgresql-on-windows) |
| Task Scheduler and backup inventory | Have an operator who can read the scheduled task and private archive inventory record the daily trigger, last successful run, retention policy, and real backup/restore outcomes. [Recovery drill](release-runbook.md#daily-backup-and-isolated-recovery) |
| Package registry | Restore approved registry connectivity or place the exact locked `wsproto` wheel in the project through the approved dependency process. Follow the lockfile hash check and run TCP and staging WSS tests. [Dependency validation](release-runbook.md#validation-commands) |
| Browser and live delivery providers | Use an interactive test desktop with browser process permissions. Set up the staging Maps and weather provider configuration through the environment and run the customer, kitchen and administrator checklist. [Browser acceptance](release-runbook.md#manual-browser-acceptance) |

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

Against the loopback PostgreSQL diagnostic URL, `python -m alembic history`, `python -m alembic heads`, `python -m alembic upgrade head --sql` and `python -m alembic downgrade head:base --sql` passed. `python -m alembic current` and `python -m pytest -p no:cacheprovider -q -m postgresql tests/test_postgresql.py --tb=line` failed at the database connection. The latter used `DHABA_TEST_DATABASE_URL=postgresql+psycopg://dhaba_test@127.0.0.1:5432/dhaba_test?connect_timeout=3` for the diagnostic probe.

Use the [release runbook](release-runbook.md) to install/configure PostgreSQL with authorization, apply migrations, specify a dedicated test database, run the guarded backup recovery drill, and execute the browser checklist. The primary commands run from `F:\day-21\dhaba-express-web\backend` after configuring `.env`:

```powershell
uv sync --locked
uv run alembic upgrade head
uv run alembic current
$env:DHABA_TEST_DATABASE_URL = 'postgresql+psycopg://dhaba_tester:URL_ENCODED_PASSWORD@127.0.0.1:5432/dhaba_test'
uv run pytest -p no:cacheprovider -q
uv run pytest -p no:cacheprovider -q tests/test_socket_transport.py
```

Use `npm run lint` and `npm run build` from `frontend/` with the backend URL configured. Complete recovery and browser checks against disposable databases before staging approval. Live provider testing, deployment acceptance and security review remain prerequisites to releasing customer traffic.

Release changes are uncommitted on `main`. The local tracking reference and `master` point to `2456fc1`. No system software, services, security settings or Git history were changed.
