"""Run Alembic over a direct connection or an injected test connection."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from dhaba.backend import models
from dhaba.backend.core.config import settings
from dhaba.backend.core.database import Base
from dhaba.backend.core.db_url import database_url, is_neon_pooled, require_direct


config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def migration_url():
    direct = settings.DATABASE_MIGRATION_URL
    if direct:
        return require_direct(database_url(direct.get_secret_value()))
    url = database_url(settings.DATABASE_URL)
    if is_neon_pooled(url):
        raise ValueError("Set DATABASE_MIGRATION_URL to the direct Neon connection for migrations")
    return url


def run_migrations_offline() -> None:
    context.configure(
        url=migration_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    if connection := config.attributes.get("connection"):
        migrate_connection(connection)
        return
    engine = create_engine(migration_url(), poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            migrate_connection(connection)
    finally:
        engine.dispose()


def migrate_connection(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
