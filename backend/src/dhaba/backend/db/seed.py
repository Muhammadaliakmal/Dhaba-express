"""Database seed data initialization."""

import os
import uuid
from sqlalchemy.ext.asyncio import AsyncSession

from dhaba.backend.core.database import async_session_factory
from dhaba.backend.core.event_loop import selector_loop
from dhaba.backend.models.user import User
from dhaba.backend.models.category import Category
from dhaba.backend.models.food import Food
from dhaba.backend.models.customization import Customization
from dhaba.backend.models.ingredient import Ingredient
from dhaba.backend.models.recipe import Recipe
from dhaba.backend.core.security import hash_password


async def init_db(session: AsyncSession) -> None:
    """Initialize database with seed data (idempotent - safe to re-run)."""
    from sqlalchemy import select

    # Create categories if not exist
    existing_cats = await session.execute(select(Category))
    if existing_cats.scalars().first():
        return  # Already seeded

    password_keys = ("SEED_ADMIN_PASSWORD", "SEED_KITCHEN1_PASSWORD", "SEED_KITCHEN2_PASSWORD", "SEED_CUSTOMER_PASSWORD")
    passwords = [os.environ.get(key, "") for key in password_keys]
    if any(len(password) < 16 for password in passwords) or len(set(passwords)) != len(password_keys):
        raise ValueError("Configure a unique password of at least 16 characters for each seed account")
    admin_password, kitchen1_password, kitchen2_password, customer_password = passwords

    # Categories
    cat_main = Category(
        id=uuid.uuid4(),
        name="Main Course",
        description="Hearty main dishes",
        is_active=True,
    )
    cat_snacks = Category(
        id=uuid.uuid4(),
        name="Snacks",
        description="Light bites and snacks",
        is_active=True,
    )
    cat_beverages = Category(
        id=uuid.uuid4(),
        name="Beverages",
        description="Hot and cold drinks",
        is_active=True,
    )
    session.add_all([cat_main, cat_snacks, cat_beverages])
    await session.flush()

    # Foods
    food_karahi = Food(
        id=uuid.uuid4(),
        category_id=cat_main.id,
        name="Chicken Karahi",
        description="Traditional Pakistani chicken curry",
        price=1200,  # Rs 12.00
        cook_seconds=120,
        is_available=True,
        is_soft_deleted=False,
    )
    food_biryani = Food(
        id=uuid.uuid4(),
        category_id=cat_main.id,
        name="Chicken Biryani",
        description="Fragrant basmati rice with chicken",
        price=350,  # Rs 3.50
        cook_seconds=90,
        is_available=True,
        is_soft_deleted=False,
    )
    food_naan = Food(
        id=uuid.uuid4(),
        category_id=cat_snacks.id,
        name="Garlic Naan",
        description="Freshly baked naan with garlic",
        price=40,  # Rs 0.40
        cook_seconds=10,
        is_available=True,
        is_soft_deleted=False,
    )
    food_chai = Food(
        id=uuid.uuid4(),
        category_id=cat_beverages.id,
        name="Masala Chai",
        description="Spiced Indian tea",
        price=25,  # Rs 0.25
        cook_seconds=5,
        is_available=True,
        is_soft_deleted=False,
    )
    food_lassi = Food(
        id=uuid.uuid4(),
        category_id=cat_beverages.id,
        name="Sweet Lassi",
        description="Chilled yogurt drink",
        price=60,  # Rs 0.60
        cook_seconds=3,
        is_available=True,
        is_soft_deleted=False,
    )
    food_samosa = Food(
        id=uuid.uuid4(),
        category_id=cat_snacks.id,
        name="Vegetable Samosa",
        description="Crispy fried pastry with spiced potato",
        price=30,  # Rs 0.30
        cook_seconds=8,
        is_available=True,
        is_soft_deleted=False,
    )
    food_kebab = Food(
        id=uuid.uuid4(),
        category_id=cat_main.id,
        name="Seekh Kebab",
        description="Minced meat skewers grilled over charcoal",
        price=200,  # Rs 2.00
        cook_seconds=15,
        is_available=True,
        is_soft_deleted=False,
    )

    session.add_all([
        food_karahi, food_biryani, food_naan, food_chai,
        food_lassi, food_samosa, food_kebab,
    ])
    await session.flush()

    # Customizations
    cust_extra_cheese = Customization(
        id=uuid.uuid4(),
        food_id=food_karahi.id,
        name="Extra Cheese",
        price_delta=50,
        is_required=False,
    )
    cust_extra_spice = Customization(
        id=uuid.uuid4(),
        food_id=food_karahi.id,
        name="Extra Spicy",
        price_delta=20,
        is_required=False,
    )
    cust_extra_meat = Customization(
        id=uuid.uuid4(),
        food_id=food_biryani.id,
        name="Extra Meat",
        price_delta=80,
        is_required=False,
    )
    cust_butter = Customization(
        id=uuid.uuid4(),
        food_id=food_naan.id,
        name="Extra Butter",
        price_delta=15,
        is_required=False,
    )

    session.add_all([cust_extra_cheese, cust_extra_spice, cust_extra_meat, cust_butter])
    await session.flush()

    # Admin user
    admin_user = User(
        id=uuid.uuid4(),
        username="admin",
        email="admin@dhabexpress.com",
        password_hash=hash_password(admin_password),
        role="admin",
        is_active=True,
    )

    # Kitchen staff
    kitchen_staff1 = User(
        id=uuid.uuid4(),
        username="kitchen1",
        email="kitchen1@dhabexpress.com",
        password_hash=hash_password(kitchen1_password),
        role="kitchen_staff",
        is_active=True,
    )
    kitchen_staff2 = User(
        id=uuid.uuid4(),
        username="kitchen2",
        email="kitchen2@dhabexpress.com",
        password_hash=hash_password(kitchen2_password),
        role="kitchen_staff",
        is_active=True,
    )

    # Customer user
    customer = User(
        id=uuid.uuid4(),
        username="customer1",
        email="customer1@example.com",
        password_hash=hash_password(customer_password),
        role="customer",
        is_active=True,
    )

    session.add_all([admin_user, kitchen_staff1, kitchen_staff2, customer])
    await session.flush()

    # Ingredients
    ing_chicken = Ingredient(
        id=uuid.uuid4(),
        name="Chicken",
        unit="g",
        current_stock=50_000,
        minimum_stock=5_000,
        is_active=True,
    )
    ing_rice = Ingredient(
        id=uuid.uuid4(),
        name="Rice",
        unit="g",
        current_stock=100_000,
        minimum_stock=10_000,
        is_active=True,
    )
    ing_flour = Ingredient(
        id=uuid.uuid4(),
        name="Flour",
        unit="g",
        current_stock=30_000,
        minimum_stock=5_000,
        is_active=True,
    )
    ing_tea = Ingredient(
        id=uuid.uuid4(),
        name="Tea Leaves",
        unit="g",
        current_stock=500,
        minimum_stock=50,
        is_active=True,
    )
    ing_potato = Ingredient(
        id=uuid.uuid4(),
        name="Potato",
        unit="g",
        current_stock=20_000,
        minimum_stock=3_000,
        is_active=True,
    )
    ing_oil = Ingredient(
        id=uuid.uuid4(),
        name="Cooking Oil",
        unit="ml",
        current_stock=10_000,
        minimum_stock=2_000,
        is_active=True,
    )
    ing_spices = Ingredient(
        id=uuid.uuid4(),
        name="Spices Mix",
        unit="g",
        current_stock=200,
        minimum_stock=20,
        is_active=True,
    )

    ing_milk = Ingredient(name="Milk", unit="ml", current_stock=5_000, minimum_stock=500)
    ing_yogurt = Ingredient(name="Yogurt", unit="g", current_stock=5_000, minimum_stock=500)

    session.add_all([
        ing_chicken, ing_rice, ing_flour, ing_tea,
        ing_potato, ing_oil, ing_spices, ing_milk, ing_yogurt,
    ])
    await session.flush()

    # Recipes - ingredient requirements per food
    # Chicken Karahi: chicken (0.5kg base), spices (50g base), oil (0.1L base)
    session.add_all([
        Recipe(
            id=uuid.uuid4(),
            food_id=food_karahi.id,
            ingredient_id=ing_chicken.id,
            base_quantity=500,  # 500g
            adjust_per_portion=250,  # +250g per portion size
            adjust_per_customization=50,  # +50g per customization
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_karahi.id,
            ingredient_id=ing_spices.id,
            base_quantity=50,
            adjust_per_portion=25,
            adjust_per_customization=10,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_karahi.id,
            ingredient_id=ing_oil.id,
            base_quantity=100,  # 100ml
            adjust_per_portion=50,
            adjust_per_customization=20,
        ),
        # Chicken Biryani: rice (0.3kg), chicken (0.3kg), spices (40g), oil (50ml)
        Recipe(
            id=uuid.uuid4(),
            food_id=food_biryani.id,
            ingredient_id=ing_rice.id,
            base_quantity=300,
            adjust_per_portion=150,
            adjust_per_customization=50,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_biryani.id,
            ingredient_id=ing_chicken.id,
            base_quantity=300,
            adjust_per_portion=150,
            adjust_per_customization=50,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_biryani.id,
            ingredient_id=ing_spices.id,
            base_quantity=40,
            adjust_per_portion=20,
            adjust_per_customization=10,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_biryani.id,
            ingredient_id=ing_oil.id,
            base_quantity=50,
            adjust_per_portion=25,
            adjust_per_customization=10,
        ),
        # Garlic Naan: flour (0.1kg), oil (10ml)
        Recipe(
            id=uuid.uuid4(),
            food_id=food_naan.id,
            ingredient_id=ing_flour.id,
            base_quantity=100,
            adjust_per_portion=50,
            adjust_per_customization=10,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_naan.id,
            ingredient_id=ing_oil.id,
            base_quantity=10,
            adjust_per_portion=5,
            adjust_per_customization=5,
        ),
        # Masala Chai: tea leaves (3g), milk (100ml)
        Recipe(
            id=uuid.uuid4(),
            food_id=food_chai.id,
            ingredient_id=ing_tea.id,
            base_quantity=3,
            adjust_per_portion=2,
            adjust_per_customization=1,
        ),
        Recipe(
            food_id=food_chai.id,
            ingredient_id=ing_milk.id,
            base_quantity=100,
            adjust_per_portion=50,
            adjust_per_customization=0,
        ),
        # Sweet Lassi: yogurt (150g)
        Recipe(
            id=uuid.uuid4(),
            food_id=food_lassi.id,
            ingredient_id=ing_yogurt.id,
            base_quantity=150,
            adjust_per_portion=75,
            adjust_per_customization=0,
        ),
        # Vegetable Samosa: potato (0.1kg), flour (0.05kg), oil (20ml)
        Recipe(
            id=uuid.uuid4(),
            food_id=food_samosa.id,
            ingredient_id=ing_potato.id,
            base_quantity=100,
            adjust_per_portion=50,
            adjust_per_customization=10,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_samosa.id,
            ingredient_id=ing_flour.id,
            base_quantity=50,
            adjust_per_portion=25,
            adjust_per_customization=5,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_samosa.id,
            ingredient_id=ing_oil.id,
            base_quantity=20,
            adjust_per_portion=10,
            adjust_per_customization=5,
        ),
        # Seekh Kebab: chicken (0.2kg), spices (30g), oil (30ml)
        Recipe(
            id=uuid.uuid4(),
            food_id=food_kebab.id,
            ingredient_id=ing_chicken.id,
            base_quantity=200,
            adjust_per_portion=100,
            adjust_per_customization=20,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_kebab.id,
            ingredient_id=ing_spices.id,
            base_quantity=30,
            adjust_per_portion=15,
            adjust_per_customization=5,
        ),
        Recipe(
            id=uuid.uuid4(),
            food_id=food_kebab.id,
            ingredient_id=ing_oil.id,
            base_quantity=30,
            adjust_per_portion=15,
            adjust_per_customization=5,
        ),
    ])

    await session.commit()
    print("Database seeded successfully!")


async def run_seed():
    """Run the seed function with a new session."""
    async with async_session_factory() as session:
        await init_db(session)


if __name__ == "__main__":
    import asyncio
    with asyncio.Runner(loop_factory=selector_loop) as runner:
        runner.run(run_seed())
