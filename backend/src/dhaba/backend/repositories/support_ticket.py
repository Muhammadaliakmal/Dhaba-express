"""Support ticket repository for data access operations."""

from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.support_ticket import SupportTicket


class SupportTicketRepository:
    """Repository for SupportTicket model operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, ticket_id: UUID) -> SupportTicket | None:
        result = await self.db.execute(
            select(SupportTicket).where(SupportTicket.id == ticket_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[SupportTicket]:
        result = await self.db.execute(
            select(SupportTicket)
            .where(SupportTicket.user_id == user_id)
            .order_by(SupportTicket.created_at.desc(), SupportTicket.id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_all(
        self, skip: int = 0, limit: int = 100, status: str | None = None
    ) -> list[SupportTicket]:
        query = select(SupportTicket)
        if status:
            query = query.where(SupportTicket.status == status)
        query = query.order_by(SupportTicket.created_at.desc(), SupportTicket.id).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def create(self, ticket: SupportTicket) -> SupportTicket:
        self.db.add(ticket)
        await self.db.flush()
        await self.db.refresh(ticket)
        return ticket

    async def admin_reply(
        self, ticket_id: UUID, reply: str, status: str
    ) -> SupportTicket | None:
        ticket = await self.get_by_id(ticket_id)
        if ticket:
            ticket.admin_reply = reply
            ticket.status = status
            ticket.resolved_at = datetime.now(timezone.utc) if status in {"resolved", "closed"} else None
            await self.db.flush()
            await self.db.refresh(ticket)
        return ticket
