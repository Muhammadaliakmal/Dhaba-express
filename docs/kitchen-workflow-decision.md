# V1 kitchen and cash workflow decision

**Status: approved for Dhaba Express V1.** This decision supersedes the earlier timing-based workflow and payment-first confirmation sequence.

## Operational rules

- Checkout validates the order, reserves stock and automatically confirms it. The order enters the waiting queue with a separate pending cash record.
- An advance cash order stays on hold until an authorized cash operator verifies receipt. At any start request, the system selects the oldest eligible confirmed order and limits the kitchen to two simultaneous preparations. Cash-on-delivery and cash-at-pickup orders can start while payment is pending.
- Kitchen staff or administrators record preparation started, cooked, and ready. Administrators record dispatch, delivery or pickup handoff. The system records the staff actor, prior state and resulting state in audit history and notifies the customer from the committed event.
- Timers provide cooking and delivery estimates and reminders. The handoff of food and receipt of cash require staff confirmation.
- Stock is reserved during checkout and restored on eligible cancellation before staff start preparation. A payment hold does not change the reservation rules.

## Cash desk procedure

1. An administrator or kitchen staff member with cash permission opens the cash desk and checks the order reference, amount, and payment method against the cash received.
2. For cash received now, confirm receipt in the cash desk. For earlier cash, enter the full order reference, the actual amount received, and the actual local receipt time. The system records the staff member who submitted the receipt and the time the cash was received. For a cancelled order, reconcile only cash received before cancellation.
3. Use the recorded receipt and audit entry for handover. An identical reconciliation replay returns the existing receipt. A conflicting second receipt is rejected. Any physical cash returned to the customer is handled separately.

## Validation

Verify the advance-payment hold, FIFO eligibility, two-stove capacity, invalid transition handling, authorization, actual handoffs, receipt replay, and staff audit history. Confirm customer notifications and reconnect snapshots reflect committed order and payment events. [Release acceptance](release-acceptance.md) · [Task tracking](tasks.md#milestone-6--payments-and-kitchen-processing)
