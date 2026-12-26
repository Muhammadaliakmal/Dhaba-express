"""Admin service - dashboard stats, staff management, tax, reports."""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID
from anyio import to_thread
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.core.security import hash_password
from dhaba.backend.models.order import Order
from dhaba.backend.models.ingredient import Ingredient
from dhaba.backend.models.user import User
from dhaba.backend.models.order_item import OrderItem
from dhaba.backend.models.payment import Payment
from dhaba.backend.models.tax_configuration import TaxConfiguration
from dhaba.backend.repositories.user import UserRepository


class AdminService:
    """Admin dashboard and management service."""

    def __init__(self, db):
        self.db = db

    async def get_dashboard_stats(self):
        """Get key statistics for admin dashboard."""
        # Total orders
        result = await self.db.execute(select(func.count(Order.id)))
        total_orders = result.scalar() or 0

        # Orders by status
        result = await self.db.execute(
            select(Order.status, func.count(Order.id))
            .group_by(Order.status)
        )
        orders_by_status = {row[0]: row[1] for row in result.all()}

        # Revenue (delivered + picked_up only)
        result = await self.db.execute(
            select(func.sum(Order.total_cents))
            .where(Order.status.in_(["delivered", "picked_up"]))
        )
        total_revenue = result.scalar() or 0

        # Average order value
        completed = orders_by_status.get("delivered", 0) + orders_by_status.get("picked_up", 0)
        avg_value = total_revenue // completed if completed else 0

        # Low stock ingredients
        result = await self.db.execute(
            select(func.count(Ingredient.id))
            .where(Ingredient.is_active, Ingredient.current_stock <= Ingredient.minimum_stock)
        )
        low_stock = result.scalar() or 0

        return {
            "total_orders": total_orders,
            "orders_by_status": orders_by_status,
            "total_revenue_cents": total_revenue,
            "average_order_value_cents": avg_value,
            "low_stock_ingredients": low_stock,
        }

    async def create_staff(self, username: str, email: str, password: str, role: str = "kitchen_staff"):
        """Create a new staff account (admin only)."""
        user = User(
            username=username,
            email=email,
            password_hash=await to_thread.run_sync(hash_password, password),
            role=role,
            is_active=True,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def get_staff(self):
        """Get all staff accounts."""
        result = await self.db.execute(
            select(User).where(User.role == "kitchen_staff")
        )
        return list(result.scalars().all())

    async def deactivate_staff(self, staff_id: UUID):
        """Deactivate a staff account."""
        result = await self.db.execute(
            select(User).where(User.id == staff_id, User.role == "kitchen_staff").with_for_update()
        )
        user = result.scalar_one_or_none()
        if user:
            user.is_active = False
            await self.db.flush()
            await self.db.refresh(user)
        return user

    async def get_tax_basis_points(self):
        tax = await self.db.get(TaxConfiguration, 1)
        return tax.basis_points if tax else 500

    async def get_tax_config(self):
        """Get current tax configuration."""
        return {"tax_percentage": await self.get_tax_basis_points() / 100, "is_active": True}

    async def update_tax_config(self, percentage: float):
        """Update tax percentage."""
        basis_points = int((Decimal(str(percentage)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        tax = await self.db.get(TaxConfiguration, 1, with_for_update=True)
        if tax is None:
            tax = TaxConfiguration(id=1)
            self.db.add(tax)
        tax.basis_points = basis_points
        await self.db.flush()
        return {"tax_percentage": basis_points / 100, "is_active": True}

    async def generate_report(self, format: str = "json", date_from: date | None = None, date_to: date | None = None):
        """Generate reports (JSON mandatory, PDF/Excel optional)."""
        period = []
        if date_from:
            period.append(Order.created_at >= datetime.combine(date_from, time.min, timezone.utc))
        if date_to and date_to < date.max:
            period.append(Order.created_at < datetime.combine(date_to + timedelta(days=1), time.min, timezone.utc))
        completed = Order.status.in_(["delivered", "picked_up"])
        result = await self.db.execute(select(func.count(Order.id)).where(completed, *period))
        total_orders = result.scalar() or 0

        result = await self.db.execute(
            select(func.sum(Order.total_cents))
            .where(completed, *period)
        )
        total_revenue = result.scalar() or 0

        # Best selling items
        result = await self.db.execute(
            select(OrderItem.food_id, func.sum(OrderItem.quantity))
            .join(Order, Order.id == OrderItem.order_id)
            .where(completed, *period)
            .group_by(OrderItem.food_id)
            .order_by(func.sum(OrderItem.quantity).desc(), OrderItem.food_id)
            .limit(5)
        )
        best_sellers = [{"food_id": str(r[0]), "count": r[1]} for r in result.all()]
        payments = await self.db.execute(
            select(Payment.method, Payment.status, func.count(Payment.id), func.sum(Payment.amount_cents))
            .join(Order, Order.id == Payment.order_id).where(*period)
            .group_by(Payment.method, Payment.status)
        )
        reservations = await self.db.scalars(select(Order.ingredient_reservation).where(completed, *period))
        consumption: dict[str, int] = {}
        for reservation in reservations:
            for ingredient, quantity in (reservation or {}).items():
                consumption[ingredient] = consumption.get(ingredient, 0) + quantity

        report = {
            "period_start": date_from.isoformat() if date_from else None,
            "period_end": date_to.isoformat() if date_to else None,
            "total_orders": total_orders,
            "total_revenue_cents": total_revenue,
            "best_selling_items": best_sellers,
            "ingredient_consumption": [{"ingredient_id": key, "quantity": qty} for key, qty in sorted(consumption.items())],
            "payment_reports": [
                {"method": method, "status": status, "count": count, "total_cents": cents}
                for method, status, count, cents in payments
            ],
            "format": format,
        }

        if format in ("pdf", "excel"):
            # PDF/Excel generation would require additional libraries
            # For now, return JSON with format indicator
            report["format"] = "json"
            report["note"] = f"{format.upper()} export requires additional libraries"

        return report


class NotificationService:
    """Notification service - in-app notifications for V1.

    Email, WhatsApp, SMS are outside V1 scope.
    Event-driven, non-blocking.
    """

    def __init__(self, db):
        self.db = db

    async def send_in_app(self, user_id: UUID, title: str, message: str):
        """Send an in-app notification to a user."""
        # In production, this would create a notification record
        # For V1, we log the notification
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"In-app notification for user {user_id}: {title} - {message}")
        return {"status": "queued", "type": "in_app"}

    async def send_email(self, *args, **kwargs):
        """Email notifications - outside V1 scope."""
        raise NotImplementedError("Email notifications outside V1 scope")

    async def send_whatsapp(self, *args, **kwargs):
        """WhatsApp notifications - outside V1 scope."""
        raise NotImplementedError("WhatsApp notifications outside V1 scope")

    async def send_sms(self, *args, **kwargs):
        """SMS notifications - outside V1 scope."""
        raise NotImplementedError("SMS notifications outside V1 scope")
