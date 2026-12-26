# Dhaba Express V1

Dhaba Express is a restaurant ordering app with customer, kitchen and administrator workflows. See the [release acceptance report](docs/release-acceptance.md) for current results and the [release runbook](docs/release-runbook.md) for PostgreSQL setup, backup, and browser verification.

## Backend setup

Prerequisites are Python 3.11+, uv, and a PostgreSQL database. Run the backend from `backend/` so the application and Alembic read the same `.env`.

```bash
cd backend
cp .env.example .env
uv sync --locked
```

Set `DATABASE_URL` to the PostgreSQL SQLAlchemy URL, such as `postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE`. Use provider-required TLS parameters for hosted PostgreSQL. Set `SECRET_KEY` to a deployment-specific secret from `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Set `CORS_ORIGINS` to the comma-separated frontend origins. Configure `GOOGLE_MAPS_API_KEY` and `RESTAURANT_ADDRESS` to enable delivery quotes.

```bash
uv run alembic upgrade head
uv run uvicorn dhaba.backend.main:app --app-dir src --loop dhaba.backend.core.event_loop:selector_loop --ws wsproto
```

The API is available at `http://localhost:8000`, Swagger at `/docs`, and database readiness at `/health`. The browser app uses the API under existing aliases. Versioned routes are published under `/api/v1`. Authentication is under `/auth` and tracking sockets are under `/ws`.

For a fresh local demonstration database, export four distinct passwords of at least 16 characters as `SEED_ADMIN_PASSWORD`, `SEED_KITCHEN1_PASSWORD`, `SEED_KITCHEN2_PASSWORD` and `SEED_CUSTOMER_PASSWORD`. Run `PYTHONPATH=src uv run python -m dhaba.backend.db.seed`. The demo users are `admin`, `kitchen1`, `kitchen2`, and `customer1`. Demo menu data is intended for local testing.

## Frontend setup

Use Node.js 20.9.0 or newer. Copy `.env.example` to `.env.local` in `frontend/` and point `NEXT_PUBLIC_API_URL` at the backend.

```bash
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

The frontend defaults to `http://localhost:3000`. Administrator and kitchen sign-ins open their respective dashboards.

## Validation

Run `uv run pytest -p no:cacheprovider -q` from `backend/` for isolated SQLite checks. Set `DHABA_TEST_DATABASE_URL` to a dedicated PostgreSQL database ending in `_test` to run the same API suite on PostgreSQL, together with the migration and concurrency checks. Use two separate empty test databases for the backup drill. The [runbook](docs/release-runbook.md) gives exact commands.

Run `npm run lint` and `npm run build` from `frontend/`. For a Windows environment that blocks Next.js child process spawning, set `DHABA_BUILD_WORKER_THREADS=1` before the build. This selects Next.js worker threads and its TypeScript API checker. If the build cannot access the roaming telemetry directory, use `NEXT_TELEMETRY_DISABLED=1` and an `APPDATA` directory writable by the build.

## Deployment configuration

The frontend target is Vercel with `frontend/` as the project root. Configure `NEXT_PUBLIC_API_URL` before the build. Run the Python backend on an ASGI host with WebSocket upgrades and HTTPS and WSS. Apply Alembic migrations before routing traffic. Use a PostgreSQL database such as Neon and check `/health` after rollout. Set the backend CORS origin allowlist to the deployed frontend URL. Keep the WebSocket query-token setting disabled for the browser application.

The [task checklist](docs/tasks.md) records verified work, remaining V1 requirements and environment blockers.
