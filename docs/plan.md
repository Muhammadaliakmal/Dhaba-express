# Dhaba Express — tasks.md

## Development Rule

Follow the workflow:

Spec → Review → Design → Review → Tasks → Build → Validate

Complete one task at a time. Test each milestone before moving forward. Do not change approved specifications without updating the documentation first.

## Milestone 1 — Project Setup

- [ ] Create GitHub repository.
- [ ] Create frontend Next.js project.
- [ ] Create backend FastAPI project.
- [ ] Configure environment variables.
- [ ] Configure Git and .gitignore.
- [ ] Run frontend and backend successfully.

Validation: Both applications start without errors.

## Milestone 2 — Database and Authentication

- [ ] Configure PostgreSQL.
- [ ] Configure SQLAlchemy.
- [ ] Create database session management.
- [ ] Create user and staff models.
- [ ] Implement password hashing.
- [ ] Implement registration and login.
- [ ] Implement role-based authorization.
- [ ] Add database rollback and error handling.

Validation: Database, registration, login and authorization tests pass.

## Milestone 3 — Menu and Customer Ordering

- [ ] Create categories and menu models.
- [ ] Create admin menu management.
- [ ] Implement menu availability.
- [ ] Implement customization and extra pricing.
- [ ] Build customer menu pages.
- [ ] Build cart.
- [ ] Implement checkout.
- [ ] Validate quantities and order totals.

Validation: Customer can create a valid order and invalid orders are rejected.

## Milestone 4 — Inventory and Recipes

- [ ] Create ingredient models.
- [ ] Create recipe models.
- [ ] Build admin recipe management.
- [ ] Calculate ingredient requirements.
- [ ] Include portion sizes and extras in calculations.
- [ ] Block orders with insufficient stock.
- [ ] Deduct stock transactionally.
- [ ] Implement low-stock alerts.
- [ ] Restore stock only for eligible cancellations.

Validation: Inventory calculations and stock-restoration tests pass.

## Milestone 5 — Payments and Kitchen

- [ ] Implement cash payment methods.
- [ ] Implement payment verification.
- [ ] Implement order confirmation.
- [ ] Implement FIFO kitchen queue.
- [ ] Enforce maximum two preparing orders.
- [ ] Implement order status changes.
- [ ] Implement admin cancellation and rejection.
- [ ] Implement customer order modification rules.

Validation: Payment, queue, concurrency and cancellation tests pass.

## Milestone 6 — Delivery and Live Tracking

- [ ] Integrate map-based distance calculation.
- [ ] Implement configurable delivery fee.
- [ ] Implement maximum delivery distance.
- [ ] Keep pickup available outside delivery limits.
- [ ] Integrate Weather API.
- [ ] Implement delivery-time estimates and fallback.
- [ ] Implement WebSocket order updates.
- [ ] Build customer tracking page.

Validation: Delivery limits, estimates and live tracking tests pass.

## Milestone 7 — Admin, Reports and Final Validation

- [ ] Complete admin dashboard.
- [ ] Complete staff management.
- [ ] Implement reviews and moderation.
- [ ] Implement support tickets.
- [ ] Implement tax configuration.
- [ ] Implement required reports.
- [ ] Implement daily database backups.
- [ ] Implement admin-controlled restore.
- [ ] Review security and permissions.
- [ ] Run backend and frontend tests.
- [ ] Run complete end-to-end tests.
- [ ] Update README and deployment instructions.

Validation: All approved acceptance criteria pass.

## Milestone 8 — Notifications and Deployment

- [ ] Configure event-driven notification service.
- [ ] Implement in-app notifications.
- [ ] Configure email notification service (out of V1 scope, optionally).
- [ ] Configure WhatsApp/SMS notifications (out of V1 scope).
- [ ] Set up daily database backups.
- [ ] Configure environment variables for production.
- [ ] Deploy frontend to Vercel.
- [ ] Deploy backend to Python hosting.
- [ ] Set up domain and SSL.
- [ ] Final validation and sign-off.

Validation: Production deployment successful; all features verified in staging.

## Build Discipline

- Work on one task at a time.
- Read AGENTS.md, spec.md, plan.md and tasks.md before coding.
- Never modify tests just to make them pass.
- Do not add unapproved features.
- Update documentation when approved requirements change.
- Commit completed milestones separately.