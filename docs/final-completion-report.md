# Dhaba Express V1 final completion report

**27 December 2026 · NOT READY FOR PRODUCTION**

The release audit started from GitHub `main` at `a66bdba4ad2796c6af140c3732fd1c9e90a7298d`. The [release acceptance report](release-acceptance.md) contains the candidate test evidence and operator actions.

| Area | Outcome |
|---|---|
| Customer | Local PostgreSQL staging verified menu, customization, registration, login, pickup checkout and retry handling, confirmation, order tracking and history, and review after pickup. |
| Admin | Local PostgreSQL staging verified dashboard statistics, order handoff, catalog, availability, inventory, recipes, staff management, cash boundaries, review moderation, support replies, reports and exports, backup status, and tax settings. |
| Kitchen | Local PostgreSQL staging verified FIFO, two active stoves, cooked and ready states, and board recovery from a network interruption. |
| Staff | Local PostgreSQL staging verified assigned work, scoped details, task completion, permitted cash receipt, and history. The administrator recorded the final handoff. |
| Backend | On Python 3.12, SQLite had 84 passes and 5 environment-dependent skips. Local PostgreSQL had 89 passes, with zero failures or skips. |
| Database | Local PostgreSQL 17.12 migration and catalog checks through revision `f21b6f22a041`, concurrency, rollback, and data relationships. The direct TLS Neon run is blocked by the guard's rejection of the saved pooled connection. |
| Security | Checked Argon2, JWT claims and expiry, account and role boundaries, payment permissions, input validation, logging, and CORS. Locked PyJWT 2.15.1 replaces the affected dependency chain. Both final package audits returned zero known vulnerabilities. |
| Backup and recovery | Local PostgreSQL restore drill verified archive integrity, counts, relationships, confirmation, and retention. Hosted daily scheduling, durable private storage and a Vercel-to-Neon restore drill are blocked. |
| WebSocket | Local TCP transport passed with `wsproto` 1.3.2. Browser HTTP fallback updated tracking without the socket. Authenticated hosted WSS and timeout recovery are blocked. |
| Responsive UI | Chrome passed 120 route/viewport checks at 1440, 820, and 390 CSS pixels across 40 routes with no observed horizontal overflow, broken images, or uncaught page errors. Keyboard skip navigation, empty cart, and menu retry passed. |
| Browser acceptance | All four roles passed local Chrome journeys against a migrated PostgreSQL staging database. A public production Chrome smoke passed. Vercel preview application acceptance remains blocked. |
| Vercel deployment | Both public services responded. Chrome used the named API. Health, flags and CORS passed. GitHub attaches successful checks for both Vercel projects to `a66bdba`; live alias SHA, project roots, runtime and protected environment settings still require project access. |
| Test results | Frontend 5 passed. ESLint, TypeScript and production build passed. See the acceptance report for local and blocked test counts. |
| Remaining external blockers | Direct TLS Neon `_test` credentials, durable backup infrastructure and isolated hosted recovery, Vercel metadata access, and isolated Vercel preview acceptance. |

## Release fixes

- Added checkout idempotency with one reservation per customer/key and a database migration.
- Fixed the review form’s rating field and the assignments page’s mobile table overflow.
- Normalized cash and inbox timestamps to UTC so repeated API responses agree across database time zones.
- Replaced the flagged JWT dependency chain. Scoped a test-only libpq override and corrected the Windows test setup for the recovery drill.
- Added configurable retention to the scheduled backup host CLI with verification before pruning, and fenced off the local-directory backend on Vercel.

The [task checklist](tasks.md) has 63 milestone rows. The counts are **34 VERIFIED, 26 PARTIAL, 3 DEFERRED, 0 OPEN**. Delivery and weather are disabled in the deployed capability response.

## Production release decision

**NOT READY FOR PRODUCTION.** Verify the candidate against isolated Neon and a hosted preview, and complete the scheduled durable backup and isolated restore before signing off.
