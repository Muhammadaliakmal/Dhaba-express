"""Support ticket service - customer ticket management."""

from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.repositories.support_ticket import SupportTicketRepository
from dhaba.backend.models.support_ticket import SupportTicket


class SupportService:
    """Support ticket business logic service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.ticket_repo = SupportTicketRepository(db)

    async def create_ticket(self, user_id: UUID, subject: str, message: str):
        """Create a new support ticket."""
        ticket = SupportTicket(
            user_id=user_id,
            subject=subject,
            message=message,
            status="open",
        )
        return await self.ticket_repo.create(ticket)

    async def get_user_tickets(self, user_id: UUID, *, skip: int = 0):
        """Get tickets for a specific user."""
        return await self.ticket_repo.get_by_user(user_id, skip=skip)

    async def get_all_tickets(self, status: str | None = None, *, skip: int = 0):
        """Get all tickets (admin view)."""
        return await self.ticket_repo.get_all(status=status, skip=skip)

    async def admin_reply(self, ticket_id: UUID, reply: str, status: str = "resolved"):
        """Admin replies to a support ticket."""
        return await self.ticket_repo.admin_reply(ticket_id, reply, status)
