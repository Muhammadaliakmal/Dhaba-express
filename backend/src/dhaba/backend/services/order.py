"""Checkout, ingredient reservation and order lifecycle."""

from collections import Counter
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.models.order import Order
from dhaba.backend.models.order_item import OrderItem
from dhaba.backend.models.payment import Payment
from dhaba.backend.repositories.food import FoodRepository
from dhaba.backend.repositories.ingredient import IngredientRepository
from dhaba.backend.repositories.order import OrderRepository
from dhaba.backend.repositories.recipe import RecipeRepository
from dhaba.backend.services.admin import AdminService
from dhaba.backend.services.delivery import DeliveryService


BEFORE_PREPARATION = {"placed", "confirmed", "waiting"}
FINAL_STATUSES = {"delivered", "picked_up", "cancelled", "rejected"}
PORTION_INCREMENTS = {"regular": 0, "large": 1, "family": 2}


class OrderService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.order_repo = OrderRepository(db)
        self.food_repo = FoodRepository(db)
        self.recipe_repo = RecipeRepository(db)
        self.ingredient_repo = IngredientRepository(db)

    async def _price_items(self, items: list[dict]):
        reservation = Counter()
        lines = []
        extras_total = 0
        for item in items:
            food = await self.food_repo.get_by_id(item["food_id"])
            if not food or not food.category.is_active or food.is_soft_deleted or not food.is_available:
                raise ValueError("Food item is unavailable")

            selected = set(item["customization_ids"])
            options = {option.id: option for option in food.customizations}
            required = {option.id for option in food.customizations if option.is_required}
            if not required <= selected <= options.keys() or len(selected) != len(item["customization_ids"]):
                raise ValueError("Invalid or missing customization")
            extras = sum(options[option_id].price_delta for option_id in selected)
            price = food.price + extras
            if price < 0:
                raise ValueError("Invalid item price")

            recipes = await self.recipe_repo.get_by_food(food.id)
            if not recipes:
                raise ValueError("Food item is unavailable")
            quantity = item["quantity"]
            extras_total += extras * quantity
            portion = item["portion_size"]
            for recipe in recipes:
                needed = (
                    recipe.base_quantity
                    + recipe.adjust_per_portion * PORTION_INCREMENTS[portion]
                    + recipe.adjust_per_customization * len(selected)
                )
                if needed < 0:
                    raise ValueError("Food item has an invalid recipe")
                reservation[recipe.ingredient_id] += needed * quantity
            lines.append(OrderItem(
                food_id=food.id,
                quantity=quantity,
                portion_size=portion,
                customization_ids=[str(option_id) for option_id in item["customization_ids"]],
                price_cents=price,
                subtotal_cents=price * quantity,
            ))
        return lines, reservation, extras_total

    async def _adjust_reservation(self, previous: Counter, next_reservation: Counter, *, apply: bool):
        for ingredient_id in sorted(previous.keys() | next_reservation.keys()):
            ingredient = await self.ingredient_repo.get_by_id(ingredient_id, lock=apply)
            change = next_reservation[ingredient_id] - previous[ingredient_id]
            if ingredient is None or (next_reservation[ingredient_id] and not ingredient.is_active):
                raise ValueError("Food item is unavailable")
            if ingredient.current_stock < change:
                raise ValueError("Insufficient stock for one or more ingredients")
            if apply:
                ingredient.current_stock -= change

    async def checkout(self, items: list[dict], pickup_delivery: str, delivery_address: str | None, *, reserve=False):
        address = delivery_address.strip() if delivery_address else None
        fee = distance = 0
        if pickup_delivery == "delivery":
            if not address:
                raise ValueError("Delivery address is required")
            delivery = await DeliveryService(self.db).quote_address(address)
            fee, distance = delivery["fee_cents"], delivery["distance_km"]

        lines, reservation, extras_total = await self._price_items(items)
        await self._adjust_reservation(Counter(), reservation, apply=reserve)
        subtotal = sum(line.subtotal_cents for line in lines)
        tax_rate = await AdminService(self.db).get_tax_basis_points()
        tax = subtotal * tax_rate // 10_000
        amounts = {
            "subtotal_cents": subtotal,
            "tax_cents": tax,
            "delivery_fee_cents": fee,
            "total_cents": subtotal + tax + fee,
            "delivery_distance_km": distance,
        }
        return amounts, lines, reservation, tax_rate, extras_total

    async def place_order(self, user_id: UUID, items: list[dict], pickup_delivery: str,
                          delivery_address: str | None = None, payment_method: str | None = None,
                          expected_total_cents: int | None = None) -> Order:
        method = payment_method or ("pickup" if pickup_delivery == "pickup" else "cod")
        if method != "advance_deposit" and method != ("pickup" if pickup_delivery == "pickup" else "cod"):
            raise ValueError("Cash payment method does not match fulfillment")
        amounts, lines, reservation, tax_rate, _ = await self.checkout(
            items, pickup_delivery, delivery_address, reserve=True,
        )
        if amounts["total_cents"] <= 0:
            raise ValueError("Order total must be positive")
        if expected_total_cents is not None and expected_total_cents != amounts["total_cents"]:
            raise HTTPException(status_code=409, detail="Order total changed. Review the new total before placing the order.")
        order = Order(
            user_id=user_id, status="waiting", confirmed_at=datetime.now(timezone.utc),
            pickup_delivery=pickup_delivery,
            delivery_address=delivery_address.strip() if pickup_delivery == "delivery" else None,
            ingredient_reservation={str(key): qty for key, qty in reservation.items()},
            tax_basis_points=tax_rate, order_items=lines,
            payment=Payment(method=method, status="pending", amount_cents=amounts["total_cents"]),
            **amounts,
        )
        self.db.add(order)
        await self.db.flush()
        return await self.order_repo.get_by_id(order.id)

    async def get_user_orders(self, user_id: UUID, status: str | None = None) -> list[Order]:
        return await self.order_repo.get_by_user(user_id, status=status)

    async def get_order(self, order_id: UUID, user_id: UUID | None = None, *, lock=False) -> Order:
        order = await self.order_repo.get_by_id(order_id, lock=lock)
        if not order or (user_id is not None and order.user_id != user_id):
            raise HTTPException(status_code=404, detail="Order not found")
        return order

    async def modify_order(self, order_id: UUID, user_id: UUID, update_data: dict) -> Order:
        order = await self.get_order(order_id, user_id, lock=True)
        if order.status not in BEFORE_PREPARATION:
            raise ValueError("Cannot modify order after preparation begins")
        if order.ingredient_reservation is None or order.tax_basis_points is None:
            raise ValueError("This order predates inventory reservations and requires staff assistance")
        if order.payment and order.payment.status != "pending":
            raise ValueError("An order with received cash requires staff assistance")
        line_id = update_data.pop("item_id", None)
        if line_id is None and len(order.order_items) != 1:
            raise ValueError("Select a line item to modify")
        selected = next((line for line in order.order_items if line_id in (None, line.id)), None)
        if not selected:
            raise ValueError("Order item not found")
        items = [
            {
                "food_id": line.food_id,
                "quantity": line.quantity,
                "portion_size": line.portion_size,
                "customization_ids": [UUID(value) for value in line.customization_ids],
            }
            for line in order.order_items
        ]
        items[order.order_items.index(selected)].update(update_data)
        lines, reservation, _ = await self._price_items(items)
        previous = Counter({UUID(key): qty for key, qty in order.ingredient_reservation.items()})
        await self._adjust_reservation(previous, reservation, apply=True)
        for original, updated in zip(order.order_items, lines, strict=True):
            original.quantity = updated.quantity
            original.customization_ids = updated.customization_ids
            original.price_cents = updated.price_cents
            original.subtotal_cents = updated.subtotal_cents
        order.ingredient_reservation = {str(key): qty for key, qty in reservation.items()}
        order.subtotal_cents = sum(line.subtotal_cents for line in lines)
        order.tax_cents = order.subtotal_cents * order.tax_basis_points // 10_000
        order.total_cents = order.subtotal_cents + order.tax_cents + order.delivery_fee_cents
        if order.total_cents <= 0:
            raise ValueError("Order total must be positive")
        if order.payment:
            order.payment.amount_cents = order.total_cents
        await self.db.flush()
        return order

    async def cancel_order(self, order_id: UUID, user_id: UUID | None, *, outcome="cancelled") -> Order:
        order = await self.get_order(order_id, user_id, lock=True)
        if order.status == outcome:
            return order
        if order.status in FINAL_STATUSES:
            raise ValueError("Cannot change a finalized order")
        if order.status in BEFORE_PREPARATION:
            if order.ingredient_reservation is None:
                raise ValueError("This order predates inventory reservations and requires staff assistance")
            previous = Counter({UUID(key): qty for key, qty in order.ingredient_reservation.items()})
            await self._adjust_reservation(previous, Counter(), apply=True)
        order.status = outcome
        order.cancelled_at = datetime.now(timezone.utc)
        await self.db.flush()
        return order
