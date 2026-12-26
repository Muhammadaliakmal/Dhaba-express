"""Verify Neon configuration and pre-connection safety without a live service."""

import pytest
from sqlalchemy.pool import NullPool

from dhaba.backend.core.config import settings
from dhaba.backend.core.database import create_database_engine
from dhaba.backend.core.db_url import database_url, require_direct
from dhaba.backend.services.backup import BackupError, _connection_info
from tests.database_safety import isolated_database_url, verify_empty_test_database


DIRECT = "postgresql://test_role:placeholder@ep-dhaba-test.us-east-2.aws.neon.tech/dhaba_test"
POOLED = DIRECT.replace("ep-dhaba-test.", "ep-dhaba-test-pooler.")


def test_neon_console_url_retains_encoded_credentials_and_sets_tls(monkeypatch):
    monkeypatch.delenv("PGSSLMODE", raising=False)
    monkeypatch.delenv("PGCHANNELBINDING", raising=False)
    url = database_url(DIRECT.replace("placeholder", "example%40secret%25"))
    assert url.drivername == "postgresql+psycopg"
    assert url.password == "example@secret%"
    assert url.query == {"sslmode": "require", "channel_binding": "require"}
    assert "example@secret" not in str(url)


def test_stronger_neon_tls_settings_survive_normalization():
    url = database_url(f"{DIRECT}?sslmode=verify-full&sslrootcert=system&channel_binding=require")
    assert url.query["sslmode"] == "verify-full"
    assert url.query["sslrootcert"] == "system"


@pytest.mark.parametrize("query", ["sslmode=disable", "sslmode=prefer", "host=other.example", "dbname=other"])
def test_neon_rejects_weak_tls_and_destination_overrides(query):
    with pytest.raises(ValueError, match="Neon"):
        database_url(f"{DIRECT}?{query}")


def test_bad_url_reports_no_credentials():
    with pytest.raises(ValueError, match="Invalid database connection URL") as exc:
        database_url("postgresql://secret-value@ep-example.neon.tech:not-a-port/dhaba_test")
    assert "secret-value" not in str(exc.value)


async def test_neon_pooled_and_direct_connections_use_one_pool(monkeypatch):
    monkeypatch.setattr(settings, "DATABASE_POOL_SIZE", 3)
    pooled = create_database_engine(POOLED)
    direct = create_database_engine(DIRECT)
    try:
        assert isinstance(pooled.pool, NullPool)
        assert direct.pool.size() == 3
        with pytest.raises(ValueError, match="direct Neon"):
            require_direct(pooled.url)
        with pytest.raises(BackupError, match="direct Neon"):
            _connection_info(POOLED)
        assert _connection_info(DIRECT)["sslmode"] in {"require", "verify-ca", "verify-full"}
        assert _connection_info(f"{DIRECT}?connect_timeout=15")["connect_timeout"] == "15"
    finally:
        await pooled.dispose()
        await direct.dispose()


def test_isolated_neon_test_url_cannot_alias_a_deployment_endpoint():
    deployment = POOLED.replace("/dhaba_test", "/dhaba_express")
    other_endpoint = DIRECT.replace("ep-dhaba-test.", "ep-isolated-qa.")
    with pytest.raises(ValueError, match="overlaps"):
        isolated_database_url(DIRECT, [deployment])
    assert isolated_database_url(other_endpoint, [deployment]).database == "dhaba_test"


@pytest.mark.parametrize("raw,reason", [
    (POOLED, "direct Neon"),
    (DIRECT.replace("dhaba_test", "neondb"), "ending in _test"),
    (f"{DIRECT}?options=-csearch_path%3Dpublic", "schema search path"),
    ("postgresql:///dhaba_test", "explicit"),
])
def test_isolated_database_rejects_unsafe_urls(raw, reason):
    with pytest.raises(ValueError, match=reason):
        isolated_database_url(raw, [])


def test_isolated_database_rejects_libpq_environment_routing(monkeypatch):
    monkeypatch.setenv("PGOPTIONS", "-c search_path=public")
    with pytest.raises(ValueError, match="routing and session overrides"):
        isolated_database_url(DIRECT, [])


def test_preflight_requires_expected_database_with_empty_public_schema():
    verify_empty_test_database("dhaba_test", ("dhaba_test", False))
    for actual in (("dhaba_express", False), ("dhaba_test", True)):
        with pytest.raises(ValueError, match="empty public schema"):
            verify_empty_test_database("dhaba_test", actual)
