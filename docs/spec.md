# Dhaba Express — V1 Specification

**Status:** Draft — Ready for final review  
**Project Type:** Full-stack restaurant ordering web application  
**Development Method:** Spec-Driven Development (SDD)

## 1. Project Overview

Dhaba Express is a complete restaurant ordering and management system.

Customers can register, browse food, customize orders, select delivery or pickup, track orders live, and pay using cash.

Restaurant administrators can manage food, ingredients, orders, staff, customers, payments, delivery, reports and support tickets.

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js + TypeScript |
| Styling | Tailwind CSS |
| Backend | Python + FastAPI |
| Database | PostgreSQL (Neon) |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Authentication | JWT + Argon2 |
| Live updates | WebSockets |
| Maps | Google Maps Platform |
| Weather | Dedicated Weather API |
| Async processing | Python asyncio |
| Deployment | Vercel + Python backend hosting |
| Testing | Pytest + frontend testing |

Tavily is not the weather provider. Weather integration will use a dedicated weather service.

## 3. User Roles

### Customer
- Register and log in.
- Browse menu.
- Customize food.
- Place orders.
- Select delivery or pickup.
- Track live order status.
- View order history.
- Submit verified reviews.
- Create support tickets.

### Admin
- Manage menu and prices.
- Manage ingredients and recipes.
- Manage inventory and stock alerts.
- Manage orders and payments.
- Manage delivery configuration.
- Manage staff accounts.
- Moderate customer reviews.
- Manage support tickets.
- View analytics and export reports.
- Configure taxes and delivery charges.
- Manage database backups.

### Kitchen Staff
- View waiting orders.
- Process orders.
- Update preparation status.
- Access only authorized staff functionality.

Only the admin can create and deactivate staff accounts.

## 4. Customer Ordering

- Customer registration and login are required.
- Customers can add multiple dishes to their cart.
- Customers can select portion sizes and extras.
- Each customization can have an additional price.
- Customer can modify an order before preparation starts.
- Modifications are not allowed after preparation begins.
- Customers can select delivery or pickup.
- Checkout displays item totals, customization charges, tax and delivery fee.

## 5. Order Management

### Order confirmation
- Orders are automatically confirmed after all validation checks pass.
- Admin can reject or cancel an order.

### Order statuses
- Confirmed
- Waiting
- Preparing
- Ready
- Out for Delivery
- Delivered
- Picked Up
- Cancelled
- Rejected

### Kitchen rules
- Maximum two orders can be preparing simultaneously.
- Additional confirmed orders remain in the waiting queue.
- FIFO: first confirmed order is processed first.
- Kitchen processing must be asynchronous.
- Failure of one order must not stop other orders.

## 6. Inventory Management

### Ingredient inventory
- Admin can create and manage ingredients.
- Admin can configure quantities and units.
- Admin can define recipes for every food item.
- Ingredient stock is automatically deducted when an order is accepted.
- Portion size affects ingredient deduction.
- Extra toppings and customizations adjust ingredient consumption.
- Orders cannot be confirmed if required ingredients are insufficient.
- Customer receives an unavailable-item message.

### Cancellation rules
- Cancellation before preparation: automatically restore deducted ingredients.
- Cancellation after preparation begins: no automatic restoration.
- Admin can manually adjust stock.

### Low-stock alerts
- Admin configures minimum stock levels.
- System automatically alerts when stock reaches or falls below the threshold.

## 7. Payment Management

V1 supports cash payments only.

### Payment methods
1. Advance cash deposit at restaurant.
2. Cash on delivery.
3. Cash at pickup counter.

### Payment verification
- Orders are automatically confirmed before advance cash verification.
- Payment remains Pending until cash is received.
- Admin or authorized staff verifies cash.
- Authorized staff marks payment Paid.
- Customer cannot mark their own payment as Paid.

Payment status must be maintained separately from order status.

## 8. Delivery Management

- Customer selects delivery or pickup.
- Map-based distance calculation.
- Admin configures maximum delivery distance.
- Orders outside the delivery limit cannot use delivery.
- Pickup remains available.
- Admin configures per-kilometre delivery rate.
- Admin configures minimum delivery fee.
- Delivery fee is calculated automatically.

## 9. Weather-Based Delivery Estimate

Weather integration is included in V1.

Business rules:

- Rain: 50-minute estimate.
- No rain: 30-minute estimate.
- Weather API unavailable: use 30-minute default and log a warning.
- Weather service failure must never stop order processing.

Use a dedicated weather API rather than Tavily.

## 10. Live Order Tracking

- Customers receive automatic order status updates.
- No manual page refresh should be necessary.
- WebSockets provide live status updates.
- Updates must be persisted in the database.
- Reconnecting customers must receive the latest order status.

## 11. Menu Management

- Admin creates and edits food items.
- Admin manages prices and descriptions.
- Admin manages customization options.
- Admin configures additional customization prices.
- Admin can mark items Available or Unavailable.
- Unavailable items remain visible but cannot be ordered.
- Soft delete removes items from the customer menu while preserving historical records.

## 12. Customer Reviews

- Only customers with completed orders can submit reviews.
- Admin can hide or remove inappropriate reviews.
- Audit history must be preserved.

## 13. Customer Support

- Customers can submit support tickets.
- Admin can view and manage tickets.
- Admin can reply to customers.
- Ticket status can be updated.
- Customers can view their ticket status.

## 14. Notifications

Support:
- In-app notifications.
- Email notifications.
- WhatsApp notifications.
- SMS notifications.

Notifications should be event-driven and must not block order processing.

## 15. Tax Management

- Admin configures the tax percentage.
- Tax is calculated automatically during checkout.
- Tax appears separately in the order summary.
- Historical orders retain their original tax calculation.

## 16. Analytics and Reports

Admin dashboard provides:
- Total orders.
- Order status statistics.
- Total revenue.
- Best-selling items.
- Sales trends.
- Ingredient consumption.
- Inventory status.
- Payment reports.

Revenue rule:
Only successfully delivered or picked-up orders count as revenue.

Reports can be exported to:
- PDF
- Excel

## 17. Database Backup

- Automatic daily database backups.
- Admin-controlled restoration.
- Backup and restore operations must be secure.
- Backup failure must be logged and reported.

## 18. Security Requirements

- Secure password hashing using Argon2.
- JWT-based authentication.
- Role-based access control.
- Protected admin and staff endpoints.
- Input validation.
- Safe SQL queries.
- Environment variables for secrets.
- No secrets in source code or logs.
- Rate limiting on sensitive endpoints.
- Audit logs for important administrative actions.

## 19. Original Python Project Concepts to Preserve

The original learning project includes these concepts:

1. Database management and sessions.
2. Decorators: command, async timer and retry.
3. Registration and authentication.
4. Menu and order management.
5. Payment and weather services.
6. Async kitchen processing with Semaphore and TaskGroup.
7. Sales reports and JSON output.

These concepts should be demonstrated through the web architecture wherever appropriate.

The original CLI interface will not be built. FastAPI routes and Next.js pages will replace CLI commands.

## 20. Acceptance Criteria

V1 is not complete until:

- Customer registration and login work.
- Food ordering and customization work.
- Insufficient inventory blocks confirmation.
- Correct ingredients are deducted.
- Cancellation restoration follows the agreed rules.
- Kitchen never exceeds two simultaneous preparing orders.
- FIFO is respected.
- Cash verification works.
- Delivery calculations work.
- Weather fallback works.
- Live tracking works.
- Admin and staff permissions are enforced.
- Reports and exports are correct.
- Daily backups are verified.
- Security and integration tests pass.
- Customer and admin workflows are manually tested.

## 21. Development Scope

V1 includes all requirements above.

New feature requests outside this specification should be recorded for V2 rather than interrupting V1 development.

## 22. Development Workflow

Follow this sequence:

**Spec → Review → Design → Review → Tasks → Build → Validate**

Rules:
- No coding before specification approval.
- One task at a time.
- Review existing documentation before implementation.
- Update documentation when requirements change.
- Write tests for business rules.
- Validate each task before moving forward.
- Do not modify or remove tests simply to make them pass.

## 23. Final Delivery

Deliver:
- Complete Next.js frontend.
- Complete Python/FastAPI backend.
- PostgreSQL database.
- Admin and staff dashboards.
- Customer ordering application.
- Automated test suite.
- README with setup instructions.
- Environment configuration example.
- Deployment instructions.
- GitHub repository.
- Customer and admin workflows are manually tested.