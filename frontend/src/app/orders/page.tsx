"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, messageOf, type Order } from "@/lib/api";
import { money, useUser } from "@/lib/shop";

export default function OrdersPage() {
  const user = useUser();
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (user?.role !== "customer") return;
    let active = true;
    api.getOrders().then((data) => { if (active) setOrders(data); })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load orders.")); });
    return () => { active = false; };
  }, [user?.role, user?.id]);

  async function update(operation: () => Promise<Order>) {
    setError("");
    setBusy(true);
    try {
      const changed = await operation();
      setOrders((previous) => previous?.map((order) => order.id === changed.id ? changed : order) ?? null);
    } catch (err: unknown) {
      setError(messageOf(err, "Could not update order."));
    } finally {
      setBusy(false);
    }
  }

  if (user === undefined) return <p className="p-5">Loading session…</p>;
  if (user?.role !== "customer") return <p className="p-5"><Link href="/login">Sign in as a customer to view your orders</Link></p>;

  return (
    <main className="mx-auto max-w-3xl p-5 text-zinc-900">
      <Link href="/" className="text-blue-700">Back to menu</Link>
      <h1 className="my-4 text-3xl font-bold">My orders</h1>
      {error && <p role="alert" className="mb-3 text-red-700">{error}</p>}
      {!orders && !error && <p role="status">Loading orders…</p>}
      {orders?.length === 0 && <p>You have no orders yet.</p>}
      <ul className="space-y-3">
        {orders?.map((order) => {
          const canEdit = ["placed", "confirmed", "waiting"].includes(order.status) && order.payment_status === "pending";
          const canCancel = !["delivered", "picked_up", "cancelled", "rejected"].includes(order.status);
          return <li key={order.id} className="space-y-2 rounded-lg border bg-white p-4">
            <Link href={`/tracking/${order.id}`} className="font-semibold text-blue-700">Track order {order.id.slice(0, 8)}</Link>
            <p className="capitalize">{order.status.replaceAll("_", " ")} · {order.pickup_delivery} · {money(order.total_cents)}</p>
            <p className="text-sm text-zinc-600">Cash payment {order.payment_status ?? "unavailable"}</p>
            {canEdit && order.items.map((item, index) => <form key={`${item.id}-${item.quantity}`} className="flex flex-wrap items-center gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                const quantity = Number(new FormData(event.currentTarget).get("quantity"));
                void update(() => api.modifyOrder(order.id, { item_id: item.id, quantity }));
              }}>
              <label className="text-sm">Item {index + 1} quantity
                <input className="ml-2 w-16 rounded border p-1" type="number" name="quantity" min={1} max={20} defaultValue={item.quantity} required />
              </label>
              <button disabled={busy} className="text-blue-700">Update quantity</button>
            </form>)}
            {canCancel && <button type="button" disabled={busy} className="text-red-700"
              onClick={() => {
                if (window.confirm("Cancel this order?")) void update(() => api.cancelOrder(order.id));
              }}>Cancel order</button>}
          </li>;
        })}
      </ul>
    </main>
  );
}
