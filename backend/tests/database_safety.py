"""Verify that PostgreSQL test connections cannot inherit deployment routing."""

import os
from collections.abc import Iterable

from sqlalchemy import text
from sqlalchemy.engine import URL

from dhaba.backend.core.db_url import database_url, is_neon, require_direct


_SAFE_QUERY_KEYS = {"sslmode", "sslrootcert", "sslcert", "sslkey", "channel_binding", "connect_timeout", "application_name"}
_ROUTING_ENV = ("PGHOST", "PGHOSTADDR", "PGPORT", "PGDATABASE", "PGUSER", "PGSERVICE", "PGOPTIONS")
TEST_DATABASE_PREFLIGHT = text("""
    SELECT current_database(), EXISTS (
        SELECT 1 FROM pg_catalog.pg_class
        WHERE relnamespace = 'public'::regnamespace
          AND relkind IN ('r', 'p', 'v', 'm', 'f', 'S')
    )
""")


def _endpoint(url: URL) -> tuple[str, int]:
    host = (url.host or "").casefold().rstrip(".")
    if is_neon(url):
        label, separator, domain = host.partition(".")
        host = label.removesuffix("-pooler") + separator + domain
    if host in {"localhost", "127.0.0.1", "::1"}:
        host = "loopback"
    return host, url.port or 5432


def isolated_database_url(raw: str, deployment_urls: Iterable[str], *, suffix: str = "_test") -> URL:
    if any(os.environ.get(name) for name in _ROUTING_ENV):
        raise ValueError("Clear libpq routing and session overrides before running PostgreSQL tests")
    candidate = require_direct(database_url(raw))
    if (candidate.drivername != "postgresql+psycopg" or not candidate.host or not candidate.username
            or not (candidate.database or "").endswith(suffix)):
        raise ValueError(f"Use an explicit, isolated PostgreSQL test URL with a database ending in {suffix}")
    if candidate.query.keys() - _SAFE_QUERY_KEYS:
        raise ValueError("The test connection cannot override the destination or schema search path")
    target_host, target_port = _endpoint(candidate)
    for raw_deployment in deployment_urls:
        deployment = database_url(raw_deployment)
        if deployment.get_backend_name() != "postgresql":
            continue
        deployment_host, deployment_port = _endpoint(deployment)
        if target_host == deployment_host and (
            is_neon(candidate) or (target_port == deployment_port and candidate.database == deployment.database)
        ):
            raise ValueError("The test target overlaps a configured application, migration, or recovery connection")
    return candidate


def verify_empty_test_database(database_name: str, result) -> None:
    current_database, public_has_objects = result
    if current_database != database_name or public_has_objects:
        raise ValueError("Use a freshly provisioned test database with an empty public schema")
