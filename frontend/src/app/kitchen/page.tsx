"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, messageOf, type KitchenOrder, type KitchenStatus } from "@/lib/api";
import { signOut, useUser } from "@/lib/shop";

async function loadKitchen() {
  const [waiting, active, status] = await Promise.all([
    api.getKitchenQueue(), api.getActiveKitchenOrders(), api.getKitchenStatus(),
  ]);
  return { waiting, active, status };
}

export default function KitchenDashboardPage() {
  const user = useUser();
  const [data, setData] = useState<{ waiting: KitchenOrder[]; active: KitchenOrder[]; status: KitchenStatus } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user?.role !== "kitchen_staff") return;
    let active = true;
    const refresh = () => loadKitchen().then((result) => {
      if (active) { setData(result); setError(""); }
    }).catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load the kitchen queue.")); });
    void refresh();
    const timer = setInterval(refresh, 10000);
    return () => { active = false; clearInterval(timer); };
  }, [user?.role]);

  async function advance(order: KitchenOrder) {
    setBusy(true);
    setError("");
    try {
      if (order.status === "waiting") await api.startPreparing(order.id);
      else await api.updateKitchenOrderStatus(order.id, order.status === "preparing" ? "cooked" : "ready");
      setData(await loadKitchen());
    } catch (err: unknown) {
      setError(messageOf(err, "Could not update order."));
    } finally {
      setBusy(false);
    }
  }

  if (user === undefined) return <p className="p-5">Loading session…</p>;
  if (user?.role !== "kitchen_staff") return <p className="p-5"><Link href="/login">Kitchen staff sign in required</Link></p>;

  return (
    <main className="mx-auto max-w-5xl p-5 text-zinc-900">
      <div className="flex justify-between"><Link href="/" className="text-blue-700">Dhaba Express</Link><button onClick={signOut}>Sign out</button></div>
      <h1 className="my-4 text-3xl font-bold">Kitchen</h1>
      {error && <p role="alert" className="my-3 text-red-700">{error}</p>}
      {!data && !error && <p role="status">Loading kitchen queue…</p>}
      {data && (
        <>
          <p className="mb-4">{data.status.orders_preparing} of {data.status.max_simultaneous_preparing} stoves in use</p>
          <div className="grid gap-5 md:grid-cols-2">
            {([["In preparation", data.active], ["Waiting", data.waiting]] as const).map(([label, orders]) => (
              <section key={label}>
                <h2 className="mb-3 text-xl font-semibold">{label}</h2>
                {!orders.length && <p>No orders.</p>}
                <ul className="space-y-3">
                  {orders.map((order, index) => (
                    <li key={order.id} className="space-y-2 rounded-lg border bg-white p-4">
                      <p className="font-semibold">Order {order.id.slice(0, 8)} · {order.status}</p>
                      <ul>{order.order_items.map((line) => <li key={line.id}>
                        {line.quantity} × {line.food_name} ({line.portion_size})
                        {line.customization_ids.length > 0 && ` · ${line.customization_ids.length} customizations`}
                      </li>)}</ul>
                      <button type="button" className="rounded bg-blue-600 px-3 py-2 text-white disabled:opacity-50"
                        disabled={busy || (order.status === "waiting" && (index !== 0 || !data.status.slots_available))}
                        onClick={() => advance(order)}>
                        {order.status === "waiting" ? "Start preparation" : order.status === "preparing" ? "Mark cooked" : "Mark ready"}
                      </button>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </div>
        </>
      )}
    </main>
  );
}
