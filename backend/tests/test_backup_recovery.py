"""Run a destructive-free logical dump and restore on two dedicated empty test databases."""

import os
from pathlib import Path

import psycopg
import pytest
from alembic import command
from sqlalchemy import create_engine, insert

from dhaba.backend.core.config import settings
from dhaba.backend.models import Category, Food
from dhaba.backend.services.backup import BackupError, create_backup, restore_backup
from tests.conftest import DEPLOYMENT_DATABASE_URLS, migration_config
from tests.database_safety import TEST_DATABASE_PREFLIGHT, isolated_database_url, verify_empty_test_database

pytestmark = pytest.mark.postgresql


def require_empty(engine):
    with engine.connect() as conn:
        verify_empty_test_database(engine.url.database, conn.execute(TEST_DATABASE_PREFLIGHT).one())


@pytest.mark.skipif(not all(os.environ.get(name) for name in (
    "DHABA_BACKUP_TEST_SOURCE_URL", "DHABA_BACKUP_TEST_RESTORE_URL",
    "DHABA_BACKUP_TEST_DIRECTORY",
)), reason="Two dedicated PostgreSQL backup/recovery databases and private backup storage are required")
def test_archive_integrity_preserves_records_and_relationships(monkeypatch):
    from pydantic import SecretStr

    source_raw = os.environ["DHABA_BACKUP_TEST_SOURCE_URL"]
    restore_raw = os.environ["DHABA_BACKUP_TEST_RESTORE_URL"]
    source = isolated_database_url(source_raw, DEPLOYMENT_DATABASE_URLS, suffix="_backup_test")
    restore = isolated_database_url(restore_raw, DEPLOYMENT_DATABASE_URLS, suffix="_restore_test")
    assert source.database != restore.database
    assert source.drivername == restore.drivername == "postgresql+psycopg"

    directory = Path(os.environ["DHABA_BACKUP_TEST_DIRECTORY"]).resolve()
    monkeypatch.setattr(settings, "DATABASE_URL", source_raw)
    monkeypatch.setattr(settings, "BACKUP_DATABASE_URL", SecretStr(source_raw))
    monkeypatch.setattr(settings, "BACKUP_RESTORE_DATABASE_URL", SecretStr(restore_raw))
    monkeypatch.setattr(settings, "BACKUP_DIRECTORY", str(directory))
    source_engine = create_engine(source)
    restore_engine = create_engine(restore)
    try:
        require_empty(source_engine)
        require_empty(restore_engine)
        with source_engine.begin() as conn:
            command.upgrade(migration_config(conn), "head")
            category_id = conn.execute(insert(Category).values(name="Backup test").returning(Category.id)).scalar_one()
            conn.execute(insert(Food).values(category_id=category_id, name="Backup test food", price=100, cook_seconds=20))

        backup = create_backup()
        from uuid import UUID
        backup_id = UUID(backup["id"])
        assert backup["record_counts"]["categories"] == 1
        assert backup["record_counts"]["foods"] == 1
        with pytest.raises(BackupError, match="confirmation"):
            restore_backup(backup_id, "wrong_destination")
        restored = restore_backup(backup_id, restore.database)
        assert restored["record_counts"] == backup["record_counts"]
        with restore_engine.connect() as conn:
            assert conn.exec_driver_sql("""
                SELECT categories.name FROM foods JOIN categories ON foods.category_id = categories.id
            """).scalar_one() == "Backup test"
        with pytest.raises(BackupError, match="not empty"):
            restore_backup(backup_id, restore.database)
    finally:
        source_engine.dispose()
        restore_engine.dispose()
