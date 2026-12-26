"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { api, messageOf, type DashboardStats } from "@/lib/api";
import { money, signOut, useUser } from "@/lib/shop";

export default function AdminDashboardPage() {
  const user = useUser();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [tax, setTax] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user?.role !== "admin") return;
    let active = true;
    Promise.all([api.getDashboardStats(), api.getTaxConfig()]).then(([data, config]) => {
      if (active) { setStats(data); setTax(config.tax_percentage); }
    }).catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load the dashboard.")); });
    return () => { active = false; };
  }, [user?.id, user?.role]);

  async function saveTax(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (tax === null) return;
    setBusy(true);
    setFeedback("");
    setError("");
    try {
      const result = await api.updateTaxConfig(tax);
      setTax(result.tax_percentage);
      setFeedback("Tax rate saved.");
    } catch (err: unknown) {
      setError(messageOf(err, "Could not save tax rate."));
    } finally {
      setBusy(false);
    }
  }

  if (user === undefined) return <p className="p-5">Loading session…</p>;
  if (user?.role !== "admin") return <p className="p-5"><Link href="/login">Administrator sign in required</Link></p>;

  return (
    <main className="mx-auto max-w-5xl p-5 text-zinc-900">
      <div className="flex items-center justify-between gap-3"><Link href="/" className="text-blue-700">Dhaba Express</Link><button onClick={signOut}>Sign out</button></div>
      <h1 className="my-4 text-3xl font-bold">Admin dashboard</h1>
      <nav className="mb-5 flex flex-wrap gap-4 text-blue-700">
        <Link href="/admin/orders">Manage orders</Link><Link href="/admin/manage">Restaurant management</Link>
        <Link href="/support">Support tickets</Link><Link href="/notifications">Inbox</Link>
      </nav>
      {error && <p role="alert" className="mb-3 text-red-700">{error}</p>}
      {!stats && !error && <p role="status">Loading statistics…</p>}
      {stats && <>
        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {([["Orders", stats.total_orders], ["Revenue", money(stats.total_revenue_cents)],
            ["Average completed order", money(stats.average_order_value_cents)], ["Low-stock ingredients", stats.low_stock_ingredients]] as const)
            .map(([label, value]) => <div key={label} className="rounded border bg-white p-4"><dt>{label}</dt><dd className="text-xl font-semibold">{value}</dd></div>)}
        </dl>
        <h2 className="my-4 text-xl font-semibold">Orders by status</h2>
        {Object.keys(stats.orders_by_status).length === 0 && <p>No orders yet.</p>}
        <ul className="mb-5 space-y-1">
          {Object.entries(stats.orders_by_status).map(([status, count]) => <li key={status} className="capitalize">{status.replaceAll("_", " ")} · {count}</li>)}
        </ul>
      </>}
      {tax !== null && <form onSubmit={saveTax} className="max-w-sm rounded border bg-white p-4">
        <h2 className="mb-3 text-xl font-semibold">Checkout tax</h2>
        <label>Percentage <input className="ml-2 w-24 rounded border p-1" type="number" step="0.01" min={0} max={100} required
          value={tax} onChange={(event) => setTax(event.target.valueAsNumber)} /></label>
        <button disabled={busy} className="ml-3 text-blue-700">Save</button>
        {feedback && <p role="status" className="mt-2">{feedback}</p>}
      </form>}
    </main>
  );
}
