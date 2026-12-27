"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState, type FormEvent } from "react";
import { api, messageOf, type Payment } from "@/lib/api";
import {
  formatDateTime, paymentLabel, paymentMethodLabel, paymentTone, titleCase,
} from "@/lib/format";
import { money } from "@/lib/shop";
import { useOperator } from "@/components/operations-shell";
import { canUseCashDesk, roleHome, UUID_PATTERN } from "@/lib/workspaces";
import { Alert, EmptyState, LoadingBlock, Notice, PageHeader, StatusBadge } from "@/components/ui";

export function CashDesk() {
  return <Suspense fallback={<LoadingBlock label="Loading cash desk…" />}><CashDeskRoute /></Suspense>;
}

function CashDeskRoute() {
  const queryOrder = useSearchParams().get("order") ?? "";
  return <CashDeskForm key={queryOrder} initialOrder={queryOrder} />;
}

function CashDeskForm({ initialOrder }: { initialOrder: string }) {
  const session = useOperator();
  const [payments, setPayments] = useState<Payment[] | null>(null);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState("");
  const [orderId, setOrderId] = useState(initialOrder);
  const [amount, setAmount] = useState("");
  const [receipt, setReceipt] = useState<Payment | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [offset, setOffset] = useState(0);
  const [filterOrder, setFilterOrder] = useState(initialOrder);
  const [view, setView] = useState<"open" | "receipts">("open");
  const hasCashAccess = canUseCashDesk(session);

  useEffect(() => {
    if (!hasCashAccess) return;
    let active = true;
    api.pendingCash(offset, filterOrder, view).then((result) => {
      if (active) { setPayments(result); setError(""); }
    }).catch((err: unknown) => {
      if (active) setError(messageOf(err, "Could not load payments."));
    });
    return () => { active = false; };
  }, [hasCashAccess, session.id, reloadKey, offset, filterOrder, view]);

  async function verify(payment: Payment) {
    const prompt = payment.status === "verified"
      ? "Finalize this verified cash receipt?"
      : `Record ${money(payment.amount_cents)} as received for order ${payment.order_id.slice(0, 8)}?`;
    if (!window.confirm(prompt)) return;
    setBusyId(payment.id);
    setError("");
    setReceipt(null);
    try {
      const result = await api.verifyPayment(payment.id);
      setReceipt(result);
      setPayments((previous) => (previous ?? []).filter((item) => item.id !== payment.id));
    } catch (err: unknown) {
      setError(messageOf(err, "Could not record this payment."));
    } finally {
      setBusyId("");
    }
  }

  async function reconcile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const receivedAt = new Date(String(new FormData(form).get("received_at")));
    const amountCents = Math.round(Number(amount) * 100);
    setReceipt(null);
    setError("");
    if (!orderId.trim()) {
      setError("Enter the full order reference from the receipt.");
      return;
    }
    if (!Number.isFinite(receivedAt.valueOf()) || !Number.isSafeInteger(amountCents) || amountCents <= 0) {
      setError("Enter the actual receipt time and a positive cash amount.");
      return;
    }
    if (!window.confirm(`Reconcile ${money(amountCents)} received on ${receivedAt.toLocaleString()}?`)) return;
    setBusyId("reconcile");
    try {
      const result = await api.reconcileCash({
        order_id: orderId.trim(), amount_cents: amountCents, received_at: receivedAt.toISOString(),
      });
      setReceipt(result);
      setReloadKey((key) => key + 1);
      setOrderId("");
      setAmount("");
      form.reset();
    } catch (err: unknown) {
      setError(messageOf(err, "Could not reconcile this receipt."));
    } finally {
      setBusyId("");
    }
  }

  function fillReconciliation(payment: Payment) {
    setOrderId(payment.order_id);
    setAmount((payment.amount_cents / 100).toFixed(2));
    document.getElementById("reconcile-form")?.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  if (!hasCashAccess) {
    return (
      <main className="page-shell page-shell-narrow">
        <PageHeader eyebrow="Cash desk" title="Cash desk" back={{ href: roleHome(session.role), label: "Back to dashboard" }} />
        <div className="panel">
          <EmptyState icon="lock" title="Cash verification permission is required">
            <p>Your account does not have permission to record or reconcile cash payments. Ask an administrator to grant access from Restaurant management → Staff.</p>
            <Link className="btn btn-secondary" href={roleHome(session.role)}>Back to dashboard</Link>
          </EmptyState>
        </div>
      </main>
    );
  }

  const pendingCount = payments?.length ?? 0;

  return (
    <main className="page-shell">
      <PageHeader
        eyebrow="Cash desk"
        title="Cash desk"
        subtitle="Confirm cash at hand or reconcile a receipt collected earlier. Every action is recorded in the audit history."
        back={{ href: roleHome(session.role), label: "Back to dashboard" }}
        actions={<button type="button" className="btn btn-secondary btn-sm" onClick={() => { setPayments(null); setError(""); setReloadKey((key) => key + 1); }}>↻ Refresh</button>}
      />

      {error && (
        <div className="mb-4 grid justify-items-start gap-2">
          <Alert>{error}</Alert>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => { setError(""); setReloadKey((key) => key + 1); }}>Try again</button>
        </div>
      )}

      {receipt && (
        <div className="mb-4">
          <Notice>
            Receipt {paymentLabel(receipt.status).toLowerCase()} for order #{receipt.order_id.slice(0, 8)} · {money(receipt.amount_cents)}
            {receipt.received_at ? ` · received ${formatDateTime(receipt.received_at)}` : ""}.
          </Notice>
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)] lg:items-start">
        <section aria-labelledby="pending-cash-heading">
          <div className="chip-row mb-3" aria-label="Cash desk view">
            {(["open", "receipts"] as const).map((tab) => <button type="button" className="chip" key={tab} aria-pressed={view === tab}
              disabled={!!busyId} onClick={() => { if (view !== tab) { setPayments(null); setOffset(0); setView(tab); } }}>
              {tab === "open" ? "Awaiting cash" : "Recorded receipts"}
            </button>)}
          </div>
          <form className="mb-4 grid items-end gap-2 sm:grid-cols-[minmax(0,1fr)_auto]" onSubmit={(event) => {
            event.preventDefault();
            const reference = String(new FormData(event.currentTarget).get("reference")).trim();
            setPayments(null); setOffset(0); setFilterOrder(reference); setError(""); setReloadKey((key) => key + 1);
          }}>
            <label className="label">Filter by order reference<input name="reference" defaultValue={initialOrder} pattern={UUID_PATTERN} /></label>
            <button className="btn btn-secondary btn-sm" disabled={!!busyId}>Filter</button>
          </form>
          <h2 id="pending-cash-heading" className="mb-3 flex flex-wrap items-center gap-2 text-lg font-extrabold tracking-tight">
            {view === "open" ? "Awaiting cash confirmation" : "Recorded receipts"} <StatusBadge tone={pendingCount > 0 ? "amber" : "green"}>{pendingCount}</StatusBadge>
          </h2>

          {!payments && !error && <LoadingBlock label="Loading cash payments…" />}

          {payments?.length === 0 && (
            <div className="panel panel-quiet">
              <p className="m-0 text-sm text-muted">{view === "open" ? "No cash payments awaiting receipt in this view." : "No recorded receipts in this view."}</p>
            </div>
          )}

          {!!payments?.length && (
            <ul className="grid gap-3">
              {payments.map((payment) => {
                const canConfirm = view === "open" && (payment.status === "pending" || Boolean(payment.receipt_status));
                return (
                  <li key={payment.id} className="panel order-card">
                    <div className="order-head">
                      <div>
                        <p className="order-id">Order #{payment.order_id.slice(0, 8)}</p>
                        <div className="order-meta">
                          <span>{paymentMethodLabel(payment.method)}</span>
                          <StatusBadge tone={paymentTone(payment.status)}>{paymentLabel(payment.status)}</StatusBadge>
                          {payment.receipt_status && (
                            <StatusBadge tone={payment.receipt_status === "reconciled" ? "green" : "blue"}>
                              Receipt {titleCase(payment.receipt_status).toLowerCase()}
                            </StatusBadge>
                          )}
                        </div>
                      </div>
                      <p className="m-0 text-xl font-extrabold tracking-tight">{money(payment.amount_cents)}</p>
                    </div>
                    {payment.received_at && (
                      <p className="m-0 text-xs text-muted">Recorded as received {formatDateTime(payment.received_at)}</p>
                    )}
                    {payment.status === "verified" && !payment.receipt_status && (
                      <p className="m-0 text-xs text-muted">This payment was verified earlier without a receipt — reconcile the original receipt before closing it.</p>
                    )}
                    <div className="order-actions">
                      {canConfirm && (
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          disabled={busyId !== ""}
                          onClick={() => void verify(payment)}
                        >
                          {busyId === payment.id
                            ? "Recording…"
                            : payment.status === "verified" ? "Finalize verified receipt" : "Confirm cash received now"}
                        </button>
                      )}
                      {view === "open" && !payment.receipt_status && (
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={busyId !== ""}
                          onClick={() => fillReconciliation(payment)}
                        >
                          Use in reconciliation
                        </button>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
          {(offset > 0 || pendingCount === 100) && <div className="operations-pagination">
            <button type="button" className="btn btn-secondary btn-sm" disabled={!offset || !!busyId} onClick={() => { setPayments(null); setOffset(offset - 100); }}>Previous</button>
            <button type="button" className="btn btn-secondary btn-sm" disabled={pendingCount < 100 || !!busyId} onClick={() => { setPayments(null); setOffset(offset + 100); }}>Next</button>
          </div>}
        </section>

        <section id="reconcile-form" className="panel scroll-mt-24" aria-labelledby="reconcile-heading">
          <h2 id="reconcile-heading" className="panel-title">Reconcile cash received earlier</h2>
          <p className="panel-sub">For a verified payment whose cash was collected before it was recorded. Use the full order reference from the receipt.</p>
          <form onSubmit={reconcile} className="grid gap-3">
            <div>
              <label className="label" htmlFor="reconcile-order">Full order reference</label>
              <input
                id="reconcile-order"
                required
                pattern={UUID_PATTERN}
                value={orderId}
                onChange={(event) => setOrderId(event.target.value)}
                placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                autoComplete="off"
                spellCheck={false}
                className="mt-1 font-mono text-xs"
              />
            </div>
            <div>
              <label className="label" htmlFor="reconcile-amount">Cash amount (PKR)</label>
              <input
                id="reconcile-amount"
                required
                inputMode="decimal"
                pattern="[0-9]+([.][0-9]{1,2})?"
                value={amount}
                onChange={(event) => setAmount(event.target.value)}
                placeholder="0.00"
                className="mt-1"
              />
            </div>
            <div>
              <label className="label" htmlFor="reconcile-received">When the cash was received (local time)</label>
              <input id="reconcile-received" className="mt-1" type="datetime-local" name="received_at" required />
            </div>
            <div>
              <button type="submit" className="btn btn-primary" disabled={busyId !== ""}>
                {busyId === "reconcile" ? <><span className="spinner" aria-hidden="true" /> Reconciling…</> : "Reconcile receipt"}
              </button>
            </div>
          </form>
          <p className="field-hint mt-3">The amount must match the order total exactly. A confirmation prompt appears before anything is saved.</p>
        </section>
      </div>
    </main>
  );
}
