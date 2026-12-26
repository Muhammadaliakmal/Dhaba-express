"""Audit log repository for data access operations."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.audit_log import AuditLog


class AuditLogRepository:
    """Repository for AuditLog model operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, log: AuditLog) -> AuditLog:
        self.db.add(log)
        await self.db.flush()
        await self.db.refresh(log)
        return log

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[AuditLog]:
        result = await self.db.execute(select(AuditLog).offset(skip).limit(limit))
        return list(result.scalars().all())