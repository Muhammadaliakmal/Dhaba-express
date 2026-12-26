"""Database engine, session management, and base model."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from dhaba.backend.core.config import settings
from dhaba.backend.core.db_url import database_url, is_neon_pooled


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy declarative models."""


def create_database_engine(connection_url: str):
    url = database_url(connection_url)
    if is_neon_pooled(url):
        # Neon owns the transaction pool. Release the client connection when the session closes.
        return create_async_engine(url, poolclass=NullPool)
    if url.get_backend_name() == "postgresql":
        return create_async_engine(url, pool_pre_ping=True, pool_size=settings.DATABASE_POOL_SIZE,
                                   max_overflow=settings.DATABASE_MAX_OVERFLOW)
    return create_async_engine(url, pool_pre_ping=True)


engine = create_database_engine(settings.DATABASE_URL)

# Create async session factory
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that provides a database session with automatic cleanup.

    Commits on success, rolls back on error, and always closes the session.
    Preserves the learning objective: database sessions with safe cleanup.
    """
    session: AsyncSession = async_session_factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


# Type alias for dependency injection
DbSession = Annotated[AsyncSession, Depends(get_db, scope="function")]
