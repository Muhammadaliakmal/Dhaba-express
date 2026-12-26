"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, messageOf, type Order } from "@/lib/api";
import { money, useUser } from "@/lib/shop";

export default function AdminOrdersPage() {
  const user = useUser();
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user?.role !== "admin") return;
    let active = true;
    api.getAdminOrders().then((data) => { if (active) setOrders(data); })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load orders.")); });
    return () => { active = false; };
  }, [user?.id, user?.role]);

  async function update(order: Order, action: string) {
    if (["cash", "cancelled", "rejected"].includes(action) &&
        !window.confirm(action === "cash" ? "Confirm the cash has been received?" : `Mark this order ${action}?`)) return;
    setBusy(true);
    setError("");
    try {
      if (action === "cash") {
        const payment = await api.getPayment(order.id);
        await api.verifyPayment(payment.id);
      } else {
        await api.updateOrderStatus(order.id, action);
      }
      setOrders(await api.getAdminOrders());
    } catch (err: unknown) {
      setError(messageOf(err, "Could not update the order."));
    } finally {
      setBusy(false);
    }
  }

  if (user === undefined) return <p className="p-5">Loading session…</p>;
  if (user?.role !== "admin") return <p className="p-5"><Link href="/login">Administrator sign in required</Link></p>;

  return (
    <main className="mx-auto max-w-4xl p-5 text-zinc-900">
      <nav className="flex gap-4 text-blue-700"><Link href="/admin">Back to admin</Link><Link href="/kitchen/cash">Cash desk</Link></nav>
      <h1 className="my-4 text-3xl font-bold">Manage orders</h1>
      {error && <p role="alert" className="mb-3 text-red-700">{error}</p>}
      {!orders && !error && <p role="status">Loading orders…</p>}
      {orders?.length === 0 && <p>No orders yet.</p>}
      <ul className="space-y-3">
        {orders?.map((order) => {
          const canCancel = !["delivered", "picked_up", "cancelled", "rejected"].includes(order.status);
          const next = order.status === "ready" ? (order.pickup_delivery === "delivery" ? "out_for_delivery" : "picked_up")
            : order.status === "out_for_delivery" ? "delivered" : null;
          return <li key={order.id} className="space-y-2 rounded-lg border bg-white p-4">
            <p className="break-words font-semibold">Order {order.id} · {money(order.total_cents)}</p>
            <p className="capitalize">{order.status.replaceAll("_", " ")} · {order.pickup_delivery}</p>
            {order.delivery_address && <p className="break-words">Delivery address · {order.delivery_address}</p>}
            <p>Cash payment {order.payment_status ?? "unavailable"}</p>
            <div className="flex flex-wrap gap-3 text-blue-700">
              {order.payment_status && order.payment_status !== "paid" && !["cancelled", "rejected"].includes(order.status)
                && <button disabled={busy} onClick={() => update(order, "cash")}>Confirm cash received</button>}
              {next && <button disabled={busy} onClick={() => update(order, next)}>Mark {next.replaceAll("_", " ")}</button>}
              {canCancel && <>
                <button disabled={busy} className="text-red-700" onClick={() => update(order, "cancelled")}>Cancel</button>
                <button disabled={busy} className="text-red-700" onClick={() => update(order, "rejected")}>Reject</button>
              </>}
            </div>
          </li>;
        })}
      </ul>
    </main>
  );
}
