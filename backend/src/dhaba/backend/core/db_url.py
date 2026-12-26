"""Normalize PostgreSQL URLs without logging connection credentials."""

import os

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


def database_url(raw: str) -> URL:
    try:
        url = make_url(raw)
    except (ArgumentError, ValueError):
        raise ValueError("Invalid database connection URL") from None
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+psycopg")
    if is_neon(url):
        if url.drivername != "postgresql+psycopg":
            raise ValueError("Neon connections must use the psycopg driver")
        if (url.query.keys() & {"host", "hostaddr", "port", "dbname", "database", "service"}
                or os.environ.get("PGHOSTADDR") or os.environ.get("PGSERVICE")):
            raise ValueError("Use the Neon host and database in the URL instead of connection overrides")
        sslmode = url.query.get("sslmode", os.environ.get("PGSSLMODE") or "require")
        if sslmode not in {"require", "verify-ca", "verify-full"}:
            raise ValueError("Neon connections require sslmode=require, verify-ca, or verify-full")
        channel_binding = url.query.get("channel_binding", os.environ.get("PGCHANNELBINDING") or "require")
        if channel_binding not in {"disable", "prefer", "require"}:
            raise ValueError("Invalid Neon channel_binding setting")
        url = url.update_query_dict({"sslmode": sslmode, "channel_binding": channel_binding})
    return url


def is_neon(url: URL) -> bool:
    return (url.host or "").lower().rstrip(".").endswith(".neon.tech")


def is_neon_pooled(url: URL) -> bool:
    return is_neon(url) and url.host.split(".", 1)[0].lower().endswith("-pooler")


def require_direct(url: URL) -> URL:
    if is_neon_pooled(url):
        raise ValueError("Use a direct Neon connection with connection pooling disabled for this operation")
    return url
