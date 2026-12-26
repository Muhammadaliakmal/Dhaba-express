"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { api, messageOf, type Payment } from "@/lib/api";
import { money, useUser } from "@/lib/shop";

export default function CashDeskPage() {
  const session = useUser();
  const [payments, setPayments] = useState<Payment[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [orderId, setOrderId] = useState("");
  const [amount, setAmount] = useState("");
  const [receipt, setReceipt] = useState<Payment | null>(null);
  const hasCashAccess = session?.role === "admin" || (session?.role === "kitchen_staff" && session.can_verify_cash);

  useEffect(() => {
    if (!hasCashAccess) return;
    let active = true;
    api.pendingCash().then((result) => { if (active) setPayments(result); })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load payments.")); });
    return () => { active = false; };
  }, [hasCashAccess, session?.id]);

  async function verify(payment: Payment) {
    const prompt = payment.status === "verified"
      ? "Finalize this verified cash receipt?"
      : `Record ${money(payment.amount_cents)} as received for order ${payment.order_id.slice(0, 8)}?`;
    if (!window.confirm(prompt)) return;
    setBusy(true);
    setError("");
    setReceipt(null);
    try {
      setReceipt(await api.verifyPayment(payment.id));
      setPayments((previous) => (previous ?? []).filter((item) => item.id !== payment.id));
    } catch (err: unknown) {
      setError(messageOf(err, "Could not record this payment."));
    } finally {
      setBusy(false);
    }
  }

  async function reconcile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const receivedAt = new Date(String(new FormData(event.currentTarget).get("received_at")));
    const amountCents = Math.round(Number(amount) * 100);
    setReceipt(null);
    if (!Number.isFinite(receivedAt.valueOf()) || !Number.isSafeInteger(amountCents) || amountCents <= 0) {
      setError("Enter the actual receipt time and a positive cash amount.");
      return;
    }
    if (!window.confirm(`Reconcile ${money(amountCents)} received on ${receivedAt.toLocaleString()}?`)) return;
    setBusy(true);
    setError("");
    try {
      const result = await api.reconcileCash({ order_id: orderId.trim(), amount_cents: amountCents, received_at: receivedAt.toISOString() });
      setReceipt(result);
      setPayments((previous) => (previous ?? []).filter((item) => item.id !== result.id));
    } catch (err: unknown) {
      setError(messageOf(err, "Could not reconcile this receipt."));
    } finally {
      setBusy(false);
    }
  }

  if (session === undefined) return <p className="p-5">Loading session…</p>;
  if (!session) return <p className="p-5"><Link href="/login">Staff sign in required</Link></p>;
  if (!hasCashAccess) return <p className="p-5">Cash verification permission is required.</p>;
  return <main className="mx-auto max-w-3xl space-y-4 p-5">
    <Link href={session.role === "admin" ? "/admin" : "/kitchen"} className="text-blue-700">Back to dashboard</Link>
    <h1 className="text-3xl font-bold">Cash desk</h1>
    {error && <p role="alert" className="text-red-700">{error}</p>}
    {!payments && !error && <p role="status">Loading cash payments…</p>}
    {payments?.length === 0 && <p>No cash payments awaiting receipt.</p>}
    <ul className="space-y-2">{payments?.map((payment) => <li key={payment.id} className="flex flex-wrap items-center justify-between gap-4 rounded border bg-white p-4">
      <div><p className="font-semibold">Order {payment.order_id.slice(0, 8)} · {money(payment.amount_cents)}</p>
        <p className="text-sm capitalize">{payment.method.replaceAll("_", " ")} · {payment.status}</p></div>
      <div className="flex flex-wrap gap-3">
        {(payment.status === "pending" || payment.receipt_status) &&
          <button type="button" className="rounded bg-blue-700 px-3 py-2 text-sm text-white disabled:opacity-50" disabled={busy}
            onClick={() => verify(payment)}>{payment.status === "verified" ? "Finalize verified receipt" : "Confirm cash received now"}</button>}
        {!payment.receipt_status &&
          <button type="button" className="text-sm text-blue-700" disabled={busy}
            onClick={() => { setOrderId(payment.order_id); setAmount((payment.amount_cents / 100).toFixed(2)); }}>Use in reconciliation</button>}
      </div>
    </li>)}</ul>
    <form onSubmit={reconcile} className="space-y-3 rounded border bg-white p-4">
      <h2 className="text-xl font-semibold">Reconcile cash received earlier</h2>
      <label className="block">Full order reference
        <input className="block w-full rounded border p-2" required value={orderId} onChange={(event) => setOrderId(event.target.value)} />
      </label>
      <label className="block">Cash amount (PKR)
        <input className="block w-full rounded border p-2" required inputMode="decimal" pattern="[0-9]+([.][0-9]{1,2})?"
          value={amount} onChange={(event) => setAmount(event.target.value)} />
      </label>
      <label className="block">When the cash was received (local time)
        <input className="block w-full rounded border p-2" type="datetime-local" name="received_at" required />
      </label>
      <button className="rounded bg-blue-700 px-3 py-2 text-white disabled:opacity-50" disabled={busy}>Reconcile receipt</button>
    </form>
    {receipt?.received_at && <p role="status" className="break-words">Receipt {receipt.receipt_status} for order {receipt.order_id}.
      {" "}{money(receipt.amount_cents)} received {new Date(receipt.received_at).toLocaleString()}.</p>}
  </main>;
}
