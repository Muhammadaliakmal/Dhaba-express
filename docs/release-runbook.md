# Dhaba Express V1 release runbook

## PostgreSQL on Windows

The workspace diagnostics found no PostgreSQL executable, Windows service, installation registry entry, or port 5432 listener. No database URL was configured. An explicit psycopg connection attempt to `127.0.0.1:5432` returned Windows error 10061 before authentication. Server version, logs and live catalog could not be inspected. An existing isolated server with matching client tools and separate test, backup-source and restore databases can satisfy these checks without a Windows service installation.

1. With installation authorization, get the supported Windows installer. Choose the PostgreSQL server and command-line tools. Set a unique administrator password, select port 5432, and leave the optional Stack Builder packages disabled unless needed. [Official PostgreSQL Windows installer](https://www.postgresql.org/download/windows/)

   From PowerShell, launch the downloaded installer by substituting its actual path below.

   ```powershell
   $pgInstaller = Read-Host 'Full path to the downloaded PostgreSQL Windows installer'
   Start-Process -FilePath (Resolve-Path -LiteralPath $pgInstaller).Path -Verb RunAs -Wait
   ```
2. In PowerShell, check the installed service and listener. Starting a stopped service requires approval and a Windows account with permission to start it. Use the exact service name from the first command.

```powershell
Get-Service -Name 'postgresql*'
Get-NetTCPConnection -LocalPort 5432 -State Listen
# Replace the example with the service name returned above, if stopped.
Start-Service -Name 'postgresql-x64-18'
Get-NetTCPConnection -LocalPort 5432 -State Listen
```

3. Use the installed tools and let psql prompt for the password. The version directory below is an example.

```powershell
$pgBin = 'C:\Program Files\PostgreSQL\18\bin'
& "$pgBin\postgres.exe" --version
& "$pgBin\pg_dump.exe" --version
& "$pgBin\pg_restore.exe" --version
& "$pgBin\pg_isready.exe" -h 127.0.0.1 -p 5432
& "$pgBin\psql.exe" -X -W -h 127.0.0.1 -p 5432 -U postgres -d postgres
```

4. Provision separate development, concurrency-test, and recovery-test databases. Enter passwords using psql's prompts, and use a different password for each role. The command creates no production database.

```sql
CREATE ROLE dhaba_app LOGIN;
\password dhaba_app
CREATE ROLE dhaba_tester LOGIN;
\password dhaba_tester
CREATE DATABASE dhaba_express OWNER dhaba_app;
CREATE DATABASE dhaba_test OWNER dhaba_tester;
CREATE DATABASE dhaba_backup_test OWNER dhaba_tester;
CREATE DATABASE dhaba_restore_test OWNER dhaba_tester;
SHOW server_version;
SHOW config_file;
SHOW hba_file;
SHOW listen_addresses;
SHOW log_directory;
SHOW logging_collector;
\q
```

Check psql's connection independently with `& "$pgBin\psql.exe" -W -h 127.0.0.1 -p 5432 -U dhaba_app -d dhaba_express -c 'select current_database(), current_user'`. If it cannot connect, inspect the service state, server log location, configured listening address, and applicable `pg_hba.conf` rule before changing configuration. A TCP error happens before PostgreSQL evaluates the database or credentials.

5. From `backend/`, copy `.env.example` to `.env` and fill in `DATABASE_URL=postgresql+psycopg://dhaba_app:URL_ENCODED_PASSWORD@127.0.0.1:5432/dhaba_express` and a freshly generated `SECRET_KEY`. Keep credentials out of source control and screenshots. Use hosted-provider TLS settings when applicable. Then run:

```powershell
Set-Location 'F:\day-21\dhaba-express-web\backend'
uv sync --locked
uv run alembic upgrade head
uv run alembic current
uv run alembic heads
uv run uvicorn dhaba.backend.main:app --app-dir src --loop dhaba.backend.core.event_loop:selector_loop --ws wsproto
```

The custom loop selects Windows-compatible asyncio behavior for psycopg. Before upgrading an existing database, verify a known-good backup and inspect for invalid legacy stock values. The migration adding nonnegative stock checks intentionally fails on invalid existing rows. Resolve discrepancies with the inventory owner from real stock records. [psycopg asynchronous connections](https://www.psycopg.org/psycopg3/docs/advanced/async.html)

## Validation commands

Run tests from `backend/`. Leave `DHABA_TEST_DATABASE_URL` unset for SQLite. With a URL, the suite creates uniquely named schemas inside the dedicated `*_test` database, migrates each schema and removes only the schema created for that case.

```powershell
uv run pytest -p no:cacheprovider -q
$env:DHABA_TEST_DATABASE_URL = 'postgresql+psycopg://dhaba_tester:URL_ENCODED_PASSWORD@127.0.0.1:5432/dhaba_test'
uv run pytest -p no:cacheprovider -q
uv run pytest -p no:cacheprovider -q -m postgresql tests/test_postgresql.py
uv run pytest -p no:cacheprovider -q tests/test_socket_transport.py
```

Confirm the PostgreSQL run passes the race tests and catalog check. The catalog test downgrades to base and upgrades again only within its empty, disposable test schema. It compares columns and foreign keys and checks selected release-critical indexes and constraints. The WebSocket test boots real Uvicorn on loopback and makes real WebSocket exchanges using the locked wsproto dependency. The ASGI-only test is a separate layer.

If dependency download is blocked in the workspace, run `uv sync --locked` on an approved network that can reach the package registry. If the approved dependency process supplies the exact locked wheel offline, verify its SHA-256 against the `wsproto` wheel entry in `backend/uv.lock` with `Get-FileHash -Algorithm SHA256`. Then install it into the existing backend environment with `uv pip install --python .venv/Scripts/python.exe --no-deps --offline 'C:\path\to\wsproto-1.3.2-py3-none-any.whl'` and run `.venv/Scripts/python.exe -m pytest -p no:cacheprovider -q -rs tests/test_socket_transport.py`. This offline command assumes the rest of the environment already matches the lockfile.

From `frontend/`, configure `.env.local` with the backend URL, and run `npm ci`, `npm test`, `npm run lint`, and `npm run build`. `npm test` validates session retry and tracking error handling with Node's built-in test runner. Browser journeys are separate. For the Windows sandbox used in the audit, the full build with type checking was run as follows:

```powershell
$env:NEXT_TELEMETRY_DISABLED = '1'
$env:APPDATA = Join-Path (Get-Location) 'node_modules'
$env:DHABA_BUILD_WORKER_THREADS = '1'
npm.cmd run build
```

## Daily backup and isolated recovery

Provision an owner-only backup directory on encrypted storage. Use a service account with read access to the source database and private write access to storage. Configure `BACKUP_DIRECTORY` as an absolute path and optionally `BACKUP_DATABASE_URL` for the backup account. Use an authenticated administrator to create a manual backup in the app, or schedule the CLI daily. PostgreSQL utilities must be on that account's PATH and compatible with the source server. The service uses a shared read-only snapshot for counts and `pg_dump`, validates archive readability with `pg_restore --list`, and writes a SHA-256 manifest alongside the archive. A scheduled failure exits with a nonzero code and logs an error without printing credentials. [PostgreSQL dump documentation](https://www.postgresql.org/docs/current/app-pgdump.html)

On Windows, create a daily task in **Task Scheduler → Create Task** with a dedicated service account, a daily trigger such as 02:00, and the following action. Configure the account environment before enabling the task and limit simultaneous runs to one.

- Program `F:\day-21\dhaba-express-web\backend\.venv\Scripts\python.exe`
- Arguments `-m dhaba.backend.db.backup`
- Start in `F:\day-21\dhaba-express-web\backend`
- Account environment `PYTHONPATH=F:\day-21\dhaba-express-web\backend\src` and required database/backup settings. The private backend `.env` may supply application settings.

Capture the task's exit status and logs through the host's scheduler or service log collection and alert on a nonzero exit, a missing daily archive or a failed recovery drill. The verifying account needs read access to the specific scheduled task and permission to inspect the backup inventory or its monitoring records. An operator who already has that access can supply the task trigger and last-run evidence without changing task permissions. Record the newest archive timestamp and configured retention policy, verify the expected archive generations, and confirm storage capacity. Retention and encryption access belong to the deployment operator. On systems with a terminal from the backend directory, the equivalent command is `$env:PYTHONPATH='src'; uv run python -m dhaba.backend.db.backup`.

Use a **fresh empty** database ending in `_restore_test`, on a recovery host or isolated environment. Configure `BACKUP_RESTORE_DATABASE_URL` only on that recovery instance. In **Admin → Restaurant management → Backups**, type the exact target database name next to a known archive and select **Restore to test database**. The app refuses the configured application/source database, a nonempty target, unknown IDs and a digest mismatch. Restore uses a single transaction without deleting existing objects, preserves audit history in the source app, and compares restored table record counts. Never give the restore account access to production. Maintain a separately tested provider recovery plan for real incidents. [PostgreSQL restore documentation](https://www.postgresql.org/docs/current/app-pgrestore.html)

For an automated drill, give the test suite the two freshly provisioned databases and an existing private output directory. The test creates synthetic records in the backup source and leaves the two dedicated test databases populated after validation.

The recovery operator can use the same safeguards from a terminal with the configured private backup directory and restore URL:

```powershell
$env:PYTHONPATH = 'src'
uv run python -m dhaba.backend.db.backup create
uv run python -m dhaba.backend.db.backup restore 'BACKUP_UUID' --confirm-database dhaba_restore_test
```

Replace `BACKUP_UUID` with the ID printed by the backup command. Run the restore subcommand only under the designated recovery account.

```powershell
$env:DHABA_BACKUP_TEST_SOURCE_URL = 'postgresql+psycopg://dhaba_tester:URL_ENCODED_PASSWORD@127.0.0.1:5432/dhaba_backup_test'
$env:DHABA_BACKUP_TEST_RESTORE_URL = 'postgresql+psycopg://dhaba_tester:URL_ENCODED_PASSWORD@127.0.0.1:5432/dhaba_restore_test'
$env:DHABA_BACKUP_TEST_DIRECTORY = 'F:\dhaba-backups-test'
uv run pytest -p no:cacheprovider -q tests/test_backup_recovery.py
```

With an operator-managed trusted archive, PostgreSQL tools can inspect it directly without connecting to the source. For direct recovery use the application's guarded restore. Avoid uploading arbitrary archive files for restore.

```powershell
& "$pgBin\pg_restore.exe" --list 'F:\dhaba-backups\BACKUP_ID.dump'
Get-FileHash -Algorithm SHA256 'F:\dhaba-backups\BACKUP_ID.dump'
& "$pgBin\psql.exe" -X -W -h 127.0.0.1 -p 5432 -U dhaba_tester -d dhaba_restore_test
```

## Manual browser acceptance

Run this checklist from an interactive Windows desktop with ordinary browser permissions. Headless Edge and Chrome both failed during Mojo IPC and Crashpad startup in the audit workspace, even with isolated temporary profiles. Use a development database, provider configuration for test delivery addresses, and separate browser profiles for the customer, second customer, kitchen and admin.

In a backend PowerShell terminal, configure the development `.env`, run `uv sync --locked`, apply `uv run alembic upgrade head`, and set the four demo passwords as described in the [README](../README.md). Then start the API on loopback.

```powershell
$env:PYTHONPATH = 'src'
uv run python -m dhaba.backend.db.seed
uv run uvicorn dhaba.backend.main:app --app-dir src --loop dhaba.backend.core.event_loop:selector_loop --ws wsproto --host 127.0.0.1 --port 8000
```

In a frontend PowerShell terminal, point `NEXT_PUBLIC_API_URL` at `http://127.0.0.1:8000` in `.env.local` and include `http://localhost:3000` in the backend's `CORS_ORIGINS`. Run `npm ci`, `npm run build` and `npm run start`, then open `http://localhost:3000`. Repeat at approximately 375px and 1440px. Check visible focus, overflow, keyboard form submission, loading feedback with network throttling, empty lists for new accounts, and clear errors for failed requests.

1. Customer: register a new account and confirm invalid form handling. Sign in, browse categories, select a portion and optional extra, add the dish and change quantity in the cart. Review the server tax, extras, delivery/pickup and cash totals. Submit pickup and a valid delivery address, then try one outside the configured zone. Place an order, modify a waiting item's quantity/portion/extra, open tracking and verify status changes without reloading. Confirm history, profile and inbox. Submit a support ticket. Verify a second customer cannot access the first customer's tracking or inbox. Check that reviews appear only for completed orders and duplicate reviews are rejected.
2. Kitchen and cash desk: place an advance cash order followed by two pickup cash orders. Confirm the advance order is visible on hold and cannot start. Start the first eligible pickup order, verify the advance receipt in Cash desk with a delegated operator, and confirm the advance order becomes next in FIFO. Start it and check that the third order waits for a stove. Allow the cooking estimate to elapse and verify the reminder leaves the order Preparing. Mark cooked, then ready. Record a delivery or pickup as an administrator, reconcile previously received cash using its actual receipt time, and repeat the request to verify that the original receipt and audit record are preserved. Check that an ordinary kitchen account cannot record or reconcile cash.
3. Admin: create/edit a category and dish, add an extra, set availability and archive a dish. Create an ingredient and recipe, set stock below its minimum, verify the alert, and check order cancellation restoration. Create a kitchen account, grant/revoke cash access, deactivate it and verify denial. Configure a delivery zone and tax. Dispatch or complete a ready order, reply to a ticket and check the customer's reply. Moderate a review and verify public removal and audit entry. View a report for a known date, download PDF and Excel, and open both. Broadcast an in-app notification, mark it read as a customer, and verify browser refresh retains the state. Verify admin-only backup and publish no destructive test to production.
4. Live tracking: open a customer's order tracking page and use the browser's Network → WS view to confirm HTTP 101, incoming status updates during staff actions, and WSS in staging. Disconnect through the browser's network controls, change order status from the staff session, then reconnect. Compare the status shown with the tracking API. Record outcomes without WebSocket authorization headers or cookies. [OWASP WebSocket security guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)

Record usernames or anonymous IDs used, browser and viewport, database revision, timestamps and outcomes. Rotate any demo credentials. A route HTTP 200, a successful production build or a passing ASGI test cannot complete this browser checklist.
