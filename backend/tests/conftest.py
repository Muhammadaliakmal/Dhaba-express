"""Run API tests on isolated SQLite or migrated PostgreSQL test schemas."""

import asyncio
import os
import secrets
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import pytest
from pytest_asyncio import is_async_test
from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.schema import CreateSchema, DropSchema

from tests.database_safety import TEST_DATABASE_PREFLIGHT, isolated_database_url, verify_empty_test_database


BACKEND_ROOT = Path(__file__).resolve().parents[1]
_DEPLOYMENT_KEYS = ("DATABASE_URL", "DATABASE_MIGRATION_URL", "BACKUP_DATABASE_URL", "BACKUP_RESTORE_DATABASE_URL")
DEPLOYMENT_DATABASE_URLS = tuple(
    value for values in (os.environ, dotenv_values(BACKEND_ROOT / ".env"))
    for key in _DEPLOYMENT_KEYS if (value := values.get(key))
)
if "DHABA_TEST_DATABASE_URL" not in os.environ:
    test_url = dotenv_values(BACKEND_ROOT / ".env.neon-test", interpolate=False).get("DHABA_TEST_DATABASE_URL")
    if test_url:
        os.environ["DHABA_TEST_DATABASE_URL"] = test_url

# Importing the app during collection must never initialize a deployment connection.
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
for name in ("DATABASE_MIGRATION_URL", "BACKUP_DIRECTORY", "BACKUP_DATABASE_URL", "BACKUP_RESTORE_DATABASE_URL"):
    os.environ[name] = ""
os.environ["RATE_LIMIT_STORAGE_URI"] = "memory://"
os.environ["DELIVERY_ENABLED"] = "true"
os.environ["WEATHER_ESTIMATES_ENABLED"] = "true"

from dhaba.backend import main
from dhaba.backend.api import websocket
from dhaba.backend.core.database import Base, get_db
from dhaba.backend.core.db_url import is_neon
from dhaba.backend.core.rate_limit import limiter


app = main.app


def pytest_addoption(parser):
    parser.addoption("--require-neon", action="store_true", help="Fail unless the suite uses an isolated Neon test database.")


def pytest_sessionstart(session):
    if session.config.getoption("--require-neon") and not os.environ.get("DHABA_TEST_DATABASE_URL"):
        raise pytest.UsageError("Set DHABA_TEST_DATABASE_URL in backend/.env.neon-test or in the test process environment.")


@pytest.hookimpl(optionalhook=True)
def pytest_asyncio_loop_factories():
    if sys.platform == "win32" and os.environ.get("DHABA_TEST_DATABASE_URL"):
        return {"postgresql_selector": asyncio.SelectorEventLoop}
    return {"default": asyncio.new_event_loop}


def migration_config(connection):
    config = Config(BACKEND_ROOT / "alembic.ini")
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    config.attributes["connection"] = connection
    return config


@pytest.fixture
def postgresql_url(pytestconfig):
    raw = os.environ.get("DHABA_TEST_DATABASE_URL")
    if not raw:
        return None
    try:
        url = isolated_database_url(raw, DEPLOYMENT_DATABASE_URLS)
    except ValueError as exc:
        pytest.fail(f"DHABA_TEST_DATABASE_URL rejected: {exc}", pytrace=False)
    if pytestconfig.getoption("--require-neon") and not is_neon(url):
        pytest.fail("--require-neon requires a direct Neon test database", pytrace=False)
    return url


@pytest.fixture(autouse=True)
async def setup_test_database(postgresql_url, monkeypatch, request):
    if not is_async_test(request.node):
        # Synchronous unit tests and the independent recovery drill own their setup.
        yield
        return
    limiter.reset()
    schema = None
    schema_created = False
    root_engine = None
    if postgresql_url:
        schema = f"dhaba_pytest_{uuid4().hex}"
        url = postgresql_url.update_query_dict({"connect_timeout": postgresql_url.query.get("connect_timeout", "5")})
        root_engine = create_async_engine(url, poolclass=NullPool, hide_parameters=True)
        engine = create_async_engine(url, poolclass=NullPool, hide_parameters=True,
                                     connect_args={"options": f"-csearch_path={schema}"})
    else:
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")

        @event.listens_for(engine.sync_engine, "connect")
        def enforce_foreign_keys(connection, _record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    sessions = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with sessions() as session, session.begin():
            yield session

    try:
        if root_engine is not None:
            async with root_engine.begin() as conn:
                if is_neon(postgresql_url):
                    transport = (await conn.get_raw_connection()).driver_connection.pgconn
                    if not transport.ssl_in_use:
                        raise ValueError("Refusing to create a test schema without an encrypted Neon connection")
                verify_empty_test_database(postgresql_url.database, (await conn.execute(TEST_DATABASE_PREFLIGHT)).one())
                await conn.execute(CreateSchema(schema))
            schema_created = True
            async with engine.begin() as conn:
                if await conn.scalar(text("SELECT current_schema()")) != schema:
                    raise ValueError("The migration connection must use only the newly created test schema")
                await conn.run_sync(lambda sync: command.upgrade(migration_config(sync), "head"))
        else:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        app.dependency_overrides[get_db] = override_get_db
        monkeypatch.setattr(main, "engine", engine)
        monkeypatch.setattr(websocket, "async_session_factory", sessions)
        yield sessions
    finally:
        app.dependency_overrides.pop(get_db, None)
        await engine.dispose()
        if root_engine is not None:
            try:
                if schema_created:
                    async with root_engine.begin() as conn:
                        await conn.execute(DropSchema(schema, cascade=True, if_exists=True))
            finally:
                await root_engine.dispose()


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
