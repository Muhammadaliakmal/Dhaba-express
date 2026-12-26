# Dhaba Express V1 — Database Schema

## 1. Overview
This document defines the PostgreSQL database schema for Dhaba Express V1. The design preserves the core learning objectives from the original `dhaba-starter` CLI project (database management, sessions, tables, relationships) while migrating from SQLite to PostgreSQL and adding the features required for a full-stack web application.

Application entity IDs use PostgreSQL `UUID` columns. SQLAlchemy generates them before insert. Direct SQL inserts must supply an ID. The singleton tax configuration uses an integer key. Timestamps use `TIMESTAMPTZ` for timezone-aware storage.

Alembic head `7e25d2714bf0` adds receipt metadata and the `ck_payments_receipt_details` consistency constraint. On 2026-12-26, the user-provided live Neon database was confirmed empty and upgraded from base through this head. Read-only verification confirmed the head, 16 public tables, 16 foreign keys and 54 indexes. The full downgrade/upgrade round trip, detailed catalog comparison and concurrency tests remain required on a dedicated isolated test database; the live schema was not downgraded. See the [release acceptance report](release-acceptance.md).

Use the direct Neon URL for migrations and schema validation. Release tests use an empty database on a separate Neon endpoint with a dedicated role and TLS. Before creating a generated schema, the test runner checks the target database name and rejects application data in `public`. The catalog round trip and cleanup apply only to the generated schema. [Neon validation setup](release-runbook.md#provision-the-isolated-neon-test-database)

---

## 2. Entity-Relationship Summary

```
users (1) → (many) orders
categories (1) → (many) foods
foods   (1) → (many) order_items
foods   (1) → (many) recipes
ingredients (1) → (many) recipes
orders  (1) → (one) payments
orders  (1) → (many) order_items
orders  (1) → (zero or one) reviews
users   (1) → (many) notifications
users   (1) → (many) support_tickets
users   (1) → (many) audit_logs
```

---

## 3. Table Definitions

### 3.1 `users`
Stores registered users with role-based access control.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique user identifier|
| `username` | VARCHAR(50) | UNIQUE, NOT NULL | Login username|
| `email` | VARCHAR(100) | UNIQUE, NOT NULL | User email address|
| `password_hash` | VARCHAR(128) | NOT NULL | Argon2 hash|
| `role` | VARCHAR(20) | NOT NULL, CHECK IN ('customer', 'admin', 'kitchen_staff') | RBAC role|
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT `now()` | Account creation time|
| `is_active` | BOOLEAN | NOT NULL, DEFAULT true | Account status|

**Indexes:**
- `ix_users_username` — UNIQUE index on username
- `ix_users_email` — UNIQUE index on email
- `ix_users_role_active` — INDEX on role + is_active for RBAC queries

---

### 3.2 `categories`
Food categories for menu organization.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique category ID|
| `name` | VARCHAR(50) | UNIQUE, NOT NULL | Category name (e.g., "Main Course", "Beverages")|
| `description` | TEXT | NULLable | Optional description|
| `is_active` | BOOLEAN | NOT NULL, DEFAULT true | Whether category is visible on menu|

**Indexes:**
- `ix_categories_name` — UNIQUE index on name

---

### 3.3 `foods`
Menu items (dishes) available for ordering.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique food ID|
| `category_id` | UUID | FK → categories.id, NOT NULL | Menu category|
| `name` | VARCHAR(100) | NOT NULL | Dish name|
| `description` | TEXT | NULLable | Optional description|
| `price` | INTEGER | NOT NULL (cents) | Base price in cents (paise)|
| `cook_seconds` | REAL | NOT NULL | Estimated cooking time in seconds|
| `is_available` | BOOLEAN | NOT NULL, DEFAULT true | Whether item is orderable|
| `is_soft_deleted` | BOOLEAN | NOT NULL, DEFAULT false | Soft delete flag (visible but not orderable)|

**Indexes:**
- `ix_foods_category_id` — INDEX on category_id for category browsing
- `ix_foods_is_available` — INDEX on availability for filtering
- `ix_foods_name` — INDEX on name for lookups

**Constraints:**
- `check price > 0` — Price must be positive

---

### 3.4 `customizations`
Extra options that can be added to a food item (e.g., "extra cheese", "extra spice").

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique customization ID|
| `food_id` | UUID | FK → foods.id, NOT NULL | Associated food item|
| `name` | VARCHAR(50) | NOT NULL | Customization name|
| `price_delta` | INTEGER | NOT NULL (cents) | Additional price in cents (can be negative for discounts)|
| `is_required` | BOOLEAN | NOT NULL, DEFAULT false | Whether this customization must be selected|

**Indexes:**
- `ix_customizations_food_id` — INDEX on food_id for item-specific customizations

---

### 3.5 `ingredients`
Restaurant inventory ingredients.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique ingredient ID|
| `name` | VARCHAR(50) | NOT NULL | Ingredient name (e.g., "chicken", "cumin")|
| `unit` | VARCHAR(20) | NOT NULL (e.g., "kg", "grams", "pcs")| Unit of measurement|
| `current_stock` | INTEGER | NOT NULL, DEFAULT 0 | Current available quantity|
| `minimum_stock` | INTEGER | NOT NULL, DEFAULT 0 | Threshold for low-stock alerts|
| `is_active` | BOOLEAN | NOT NULL, DEFAULT true | Whether ingredient is in use|

**Indexes:**
- `ix_ingredients_name` — INDEX on name for lookups
- `ix_ingredients_current_stock` — INDEX on stock for alert queries
- `ix_ingredients_minimum_stock` — INDEX on minimum stock for threshold checks

---

### 3.6 `recipes`
Ingredient requirements for each food item. Defines base quantities and adjustment rules.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique recipe ID|
| `food_id` | UUID | FK → foods.id, NOT NULL | Associated food item|
| `ingredient_id` | UUID | FK → ingredients.id, NOT NULL | Required ingredient|
| `base_quantity` | INTEGER | NOT NULL (units in ingredient's unit) | Quantity for standard portion|
| `adjust_per_portion` | INTEGER | NOT NULL (units) | Additional quantity per portion size increment (e.g., +2 for "double")|
| `adjust_per_customization` | INTEGER | NOT NULL (units) | Additional quantity per selected customization|

**Indexes:**
- `ix_recipes_food_id` — INDEX on food_id for ingredient requirements per dish
- `ix_recipes_ingredient_id` — INDEX on ingredient_id for dish consumption tracking

**Constraints:**
- `UNIQUE(food_id, ingredient_id)` — One recipe row per food+ingredient combination

---

### 3.7 `orders`
Customer orders placed through the system.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique order ID|
| `user_id` | UUID | FK → users.id, NOT NULL | Customer who placed the order|
| `status` | VARCHAR(20) | NOT NULL, DEFAULT 'placed' | Order status (see statuses below)|
| `total_cents` | INTEGER | NOT NULL | Order total in cents (including tax, delivery, customizations)|
| `subtotal_cents` | INTEGER | NOT NULL | Item subtotal before tax + delivery|
| `tax_cents` | INTEGER | NOT NULL | Calculated tax amount|
| `delivery_fee_cents` | INTEGER | NOT NULL | Delivery fee (0 for pickup)|
| `pickup_delivery` | VARCHAR(10) | NOT NULL, CHECK IN ('pickup', 'delivery') | Order delivery type|
| `delivery_address` | VARCHAR(500) | NULLable | Delivery address (NULL for pickup)|
| `delivery_distance_km` | DOUBLE PRECISION | NULLable (0 if pickup) | Distance from restaurant to customer|
| `portion_size` | VARCHAR(10) | NOT NULL, DEFAULT 'regular' | Portion size (regular, large, family, etc.)|
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT `now()` | Order creation time|
| `updated_at` | TIMESTAMPTZ | NOT NULL, DEFAULT `now()` | Last status update time|
| `confirmed_at` | TIMESTAMPTZ | NULLable | When order was confirmed|
| `cancelled_at` | TIMESTAMPTZ | NULLable | When order was cancelled|
| `ingredients_restored` | BOOLEAN | NULLable | Whether the reservation was restored for this cancellation or rejection. Historical outcomes without a recorded result are null. |
| `ingredient_reservation` | JSON | NULLable | Reserved quantities keyed by ingredient UUID, used to restore stock from the original snapshot |
| `tax_basis_points` | INTEGER | NULLable | Tax rate applied at checkout |

**Order Statuses (ENUM constraint):**
`'placed'`, `'confirmed'`, `'waiting'`, `'preparing'`, `'cooked'`, `'ready'`, `'out_for_delivery'`, `'delivered'`, `'picked_up'`, `'cancelled'`, `'rejected'`

**Indexes:**
- `ix_orders_user_id` — INDEX on user_id for customer order history
- `ix_orders_status` — INDEX on status for queue filtering
- `ix_orders_created_at` — INDEX on created_at for reporting
- `ix_orders_user_status` — COMPOSITE index on user_id + status for common queries

**Constraints:**
- `check total_cents >= subtotal_cents + tax_cents + delivery_fee_cents` — Total must cover all components
- `check portion_size IN ('regular', 'large', 'family')` — Allowed portion sizes

---

### 3.8 `order_items`
Line items within an order (one order has many items).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique item ID|
| `order_id` | UUID | FK → orders.id, NOT NULL | Parent order|
| `food_id` | UUID | FK → foods.id, NOT NULL | Menu item|
| `quantity` | INTEGER | NOT NULL, CHECK > 0 | Number of this dish|
| `portion_size` | VARCHAR(10) | NOT NULL, DEFAULT 'regular' | Portion size for this line item|
| `customization_ids` | JSON | NOT NULL | Array of selected customization UUID strings |
| `food_name_snapshot` | VARCHAR(100) | NULLable | Item name captured when the order was placed |
| `customization_names` | JSON | NULLable | Names captured when an order or edit was accepted |
| `ingredients_per_unit` | JSON | NULLable | Reserved ingredient quantities per unit for this line |
| `price_cents` | INTEGER | NOT NULL | Price of this line at purchase time|
| `subtotal_cents` | INTEGER | NOT NULL | quantity × price_cents|

**Indexes:**
- `ix_order_items_order_id` — INDEX on order_id for order item retrieval
- `ix_order_items_food_id` — INDEX on food_id for menu analytics

---

### 3.9 `payments`
Payment records for orders (cash only in V1).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique payment ID|
| `order_id` | UUID | FK → orders.id, UNIQUE, NOT NULL | Associated order|
| `method` | VARCHAR(20) | NOT NULL, CHECK IN ('advance_deposit', 'cod', 'pickup') | Payment method|
| `status` | VARCHAR(15) | NOT NULL, CHECK IN ('pending', 'verified', 'paid') | Payment status|
| `amount_cents` | INTEGER | NOT NULL | Payment amount|
| `verified_by` | UUID | FK → users.id, NULLable | Admin/staff who verified|
| `verified_at` | TIMESTAMPTZ | NULLable | When payment was verified|
| `receipt_recorded_by` | UUID | FK → users.id, NULLable | Authorized staff member who recorded the cash receipt |
| `received_at` | TIMESTAMPTZ | NULLable | Actual receipt time, supplied by staff for a reconciliation |
| `receipt_status` | VARCHAR(12) | NULLable | `recorded` or `reconciled`. Historical payments may lack this metadata. |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT `now()` | Payment record creation|

**Indexes:**
- `ix_payments_order_id` — UNIQUE index on order_id (one payment per order)
- `ix_payments_status` — INDEX on status for payment reporting

**Constraints:**
- `check amount_cents > 0` — Positive payment amount
- Advance cash must be Verified or Paid before the order moves from `waiting` to `preparing`. Checkout confirmation is independent of payment verification.
- The recording actor, actual receipt time and receipt status must be populated together. The recorded payment must be Verified or Paid. The existing unique order ID and order row lock protect against duplicate recording.

---

### 3.10 `delivery_zones`
Administratively configured delivery areas with pricing.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique zone ID|
| `name` | VARCHAR(50) | UNIQUE, NOT NULL | Zone name (e.g., "Koramangala", "HSR Layout")|
| `max_distance_km` | REAL | NOT NULL | Maximum delivery distance|
| `rate_per_km` | INTEGER | NOT NULL (cents per km) | Delivery rate|
| `min_fee_cents` | INTEGER | NOT NULL (minimum fee in cents)| Minimum delivery fee|
| `is_active` | BOOLEAN | NOT NULL, DEFAULT true | Whether zone is active|

**Indexes:**
- `ix_delivery_zones_name` — UNIQUE index on name
- `ix_delivery_zones_max_distance` — INDEX on max distance for validation

**Constraints:**
- `check max_distance_km > 0`
- `check rate_per_km > 0`
- `check min_fee_cents >= 0`

---

### 3.11 `support_tickets`
Customer support tickets.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique ticket ID|
| `user_id` | UUID | FK → users.id, NOT NULL | Customer who submitted|
| `subject` | VARCHAR(100) | NOT NULL | Ticket subject/title|
| `status` | VARCHAR(20) | NOT NULL, DEFAULT 'open' | Ticket status (open, in_progress, resolved, closed)|
| `message` | TEXT | NOT NULL | Ticket description|
| `admin_reply` | TEXT | NULLable | Admin/staff response|
| `resolved_at` | TIMESTAMPTZ | NULLable | When ticket was resolved|
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT `now()` | Ticket creation|
| `updated_at` | TIMESTAMPTZ | NOT NULL, DEFAULT `now()` | Last status change|

**Indexes:**
- `ix_support_tickets_user_id` — INDEX on user_id for customer's tickets
- `ix_support_tickets_status` — INDEX on status for ticket management

---

### 3.12 `audit_logs`
Audit trail for important administrative actions.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, NOT NULL | Unique log ID|
| `user_id` | UUID | FK → users.id, NOT NULL | Administrator who performed action|
| `action` | VARCHAR(50) | NOT NULL | Action performed (e.g., 'order_cancelled', 'staff_created')|
| `target_table` | VARCHAR(50) | NOT NULL | Table affected|
| `target_id` | UUID | NOT NULL | Record ID affected|
| `details` | JSONB | NULLable | Additional context|
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT `now()`| When action occurred|

**Indexes:**
- `ix_audit_logs_created_at` — INDEX on created_at for auditing queries
- `ix_audit_logs_user_table` — COMPOSITE on user_id + target_table

---

### 3.13 `tax_configuration`

Stores the checkout tax rate as `basis_points` between 0 and 10,000. The only permitted primary key is `id = 1`. Each confirmed order retains its own applied tax rate and amounts.

### 3.14 `reviews`

Stores one review per completed order with foreign keys to the order and customer. Ratings range from 1 to 5. Moderation records one of `visible`, `hidden`, or `removed`; the row remains available for administration and audit. The application checks ownership and completion before accepting a review.

### 3.15 `notifications`

Stores in-app inbox entries by recipient (`user_id`) and optional order reference (`order_id`). `title`, `message`, and `created_at` are required. `read_at` is nullable and updated only by the recipient. The inbox index covers `(user_id, created_at)`.

## 4. Soft Delete Pattern
Instead of hard deletes, the following tables use `is_soft_deleted` flag:
- `foods` — Items remain in database but are marked unavailable on customer menu
- `users` — Accounts can be deactivated by admin (not deleted)
- `categories` — Categories can be deactivated

Soft-deleted records are excluded from customer-facing queries via `WHERE is_soft_deleted = false` but are preserved for historical/audit purposes.

---

## 5. Index Strategy for Common Queries

| Query Pattern | Recommended Index |
|---|---|
| `SELECT * FROM orders WHERE user_id = ?` | `ix_orders_user_id` |
| `SELECT * FROM orders WHERE status = 'waiting'` | `ix_orders_status` |
| `SELECT * FROM foods WHERE category_id = ? AND is_available = true` | Composite: `(category_id, is_available)` |
| `SELECT * FROM ingredients WHERE current_stock <= minimum_stock` | Partial index: `(WHERE current_stock <= minimum_stock)` |
| `SELECT * FROM order_items WHERE order_id = ?` | `ix_order_items_order_id` |
| `SELECT * FROM payments WHERE order_id = ?` | `ix_payments_order_id` |
| `SELECT * FROM support_tickets WHERE user_id = ?` | `ix_support_tickets_user_id` |

---

## 6. Migration from Existing CLI (dhaba-starter)
The original `dhaba-starter` project used SQLite with these tables:

| CLI Table | New PostgreSQL Table | Mapping |
|---|---|---|
| `users` (id, username, password_hash) | `users` (id, username, password_hash, + email, role, timestamps) | Extended with web-auth fields|
| `menu` (name, price, cook_seconds) | `foods` (id, category_id, name, description, price, cook_seconds, is_available, is_soft_deleted) | Added category, availability, soft-delete|
| `orders` (id, user_id, dish, quantity, total, status) | `orders` + `order_items` (normalized) | Split into order header + line items|
| N/A | `recipes` | New: ingredient requirements per dish|
| N/A | `ingredients` | New: inventory tracking|
| N/A | `payments` | New: cash payment workflow|
| N/A | `delivery_zones` | New: delivery fee configuration|
| N/A | `support_tickets` | New: support ticket system|
| N/A | `audit_logs` | New: audit trail|

**Preserved concepts:**
- Table schemas for core entities (users, menu/foods, orders) are maintained and extended
- `create_tables()` concept maps to SQLAlchemy `metadata.create_all()` + Alembic migrations
- Inventory deduction logic maps to `recipes` + `ingredients` transactional update
- Report generation logic maps to aggregated queries against new schema

---

## 7. SQLAlchemy Model Naming Convention
- Model class name matches table name (PascalCase → snake_case via `__tablename__`)
- Relationships use `back_populates` for bidirectional access
- Application UUID primary keys use the SQLAlchemy model default.
- Common timestamp columns use database defaults. SQLAlchemy updates `updated_at` on application writes where the model declares it.
