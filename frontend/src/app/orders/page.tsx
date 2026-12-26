"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { api, messageOf, type Food, type Order, type Portion, type Review } from "@/lib/api";
import { money, useUser } from "@/lib/shop";

type Item = Order["items"][number];
type LineChange = { item_id: string; quantity: number; portion_size: Portion; customization_ids?: string[] };

export default function OrdersPage() {
  const user = useUser();
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [hasMore, setHasMore] = useState(false);

  useEffect(() => {
    if (user?.role !== "customer") return;
    let active = true;
    Promise.all([api.getOrders(), api.myReviews()]).then(([data, ownReviews]) => {
      if (active) { setOrders(data); setReviews(ownReviews); setHasMore(data.length === 20); }
    }).catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load orders.")); });
    return () => { active = false; };
  }, [user?.role, user?.id]);

  async function update(operation: () => Promise<Order>) {
    setError("");
    setBusy(true);
    try {
      const changed = await operation();
      setOrders((previous) => previous?.map((order) => order.id === changed.id ? changed : order) ?? null);
      return true;
    } catch (err: unknown) {
      setError(messageOf(err, "Could not update order."));
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function loadMore() {
    if (!orders) return;
    setBusy(true);
    setError("");
    try {
      const page = await api.getOrders({ skip: orders.length, limit: 20 });
      setOrders([...orders, ...page.filter((order) => !orders.some((existing) => existing.id === order.id))]);
      setHasMore(page.length === 20);
    } catch (err: unknown) {
      setError(messageOf(err, "Could not load more orders."));
    } finally {
      setBusy(false);
    }
  }

  async function submitReview(event: FormEvent<HTMLFormElement>, orderId: string) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setError("");
    setBusy(true);
    try {
      const review = await api.reviewOrder(orderId, Number(values.get("rating")), String(values.get("comment")));
      setReviews((previous) => [...previous, review]);
    } catch (err: unknown) {
      setError(messageOf(err, "Could not submit review."));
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
          const review = reviews.find((entry) => entry.order_id === order.id);
          return <li key={order.id} className="space-y-2 rounded-lg border bg-white p-4">
            <Link href={`/tracking/${order.id}`} className="font-semibold text-blue-700">Track order {order.id.slice(0, 8)}</Link>
            <p className="capitalize">{order.status.replaceAll("_", " ")} · {order.pickup_delivery} · {money(order.total_cents)}</p>
            <p className="text-sm text-zinc-600">Cash payment {order.payment_status ?? "unavailable"}</p>
            <ul className="space-y-2">
              {order.items.map((item) => <li key={item.id} className="border-t pt-2 text-sm">
                {item.quantity} × {item.food_name} ({item.portion_size})
                {item.customization_names?.length ? ` · ${item.customization_names.join(", ")}` : ""}
                {canEdit && <LineEditor key={`${item.id}-${item.quantity}-${item.portion_size}-${item.customization_ids.join("-")}`}
                  item={item} busy={busy} submit={(change) => update(() => api.modifyOrder(order.id, change))} />}
              </li>)}
            </ul>
            {canCancel && <button type="button" disabled={busy} className="text-red-700"
              onClick={() => {
                if (window.confirm("Cancel this order?")) void update(() => api.cancelOrder(order.id));
              }}>Cancel order</button>}
            {review && <p className="text-sm">Your review · {review.rating}/5 · {review.status}</p>}
            {!review && ["delivered", "picked_up"].includes(order.status) && <form className="grid gap-2 border-t pt-3"
              onSubmit={(event) => submitReview(event, order.id)}>
              <label className="text-sm">Rating <select name="rating" defaultValue="5" className="rounded border p-1">
                {[5, 4, 3, 2, 1].map((rating) => <option key={rating} value={rating}>{rating}/5</option>)}
              </select></label>
              <label className="grid gap-1 text-sm">Comment<textarea name="comment" maxLength={2000} className="rounded border p-2" /></label>
              <button className="justify-self-start rounded bg-blue-700 px-3 py-2 text-sm text-white" disabled={busy}>Submit review</button>
            </form>}
          </li>;
        })}
      </ul>
      {hasMore && <button type="button" disabled={busy} className="mt-3 text-blue-700" onClick={loadMore}>Load more orders</button>}
    </main>
  );
}

function LineEditor({ item, busy, submit }: {
  item: Item; busy: boolean; submit: (change: LineChange) => Promise<boolean>;
}) {
  const [editing, setEditing] = useState(false);
  const [food, setFood] = useState<Food | null>(null);
  const [optionsError, setOptionsError] = useState("");
  const [checked, setChecked] = useState(item.customization_ids);

  useEffect(() => {
    if (!editing) return;
    let active = true;
    api.getFood(item.food_id).then((data) => { if (active) setFood(data); })
      .catch(() => { if (active) setOptionsError("Current customization options are unavailable."); });
    return () => { active = false; };
  }, [editing, item.food_id]);

  if (!editing) return <button type="button" disabled={busy} className="ml-3 text-blue-700" onClick={() => setEditing(true)}>Edit item</button>;

  return <form className="my-2 space-y-2 rounded border p-3" onSubmit={(event) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const selected = food?.customizations.filter((option) => checked.includes(option.id) || option.is_required).map((option) => option.id);
    void submit({
      item_id: item.id, quantity: Number(data.get("quantity")),
      portion_size: String(data.get("portion")) as Portion,
      customization_ids: selected,
    }).then((ok) => { if (ok) setEditing(false); });
  }}>
    <div className="flex flex-wrap gap-3">
      <label>Quantity <input name="quantity" type="number" min={1} max={20} required className="w-16 rounded border p-1" defaultValue={item.quantity} /></label>
      <label>Portion <select name="portion" defaultValue={item.portion_size} className="rounded border p-1">
        <option value="regular">Regular</option><option value="large">Large</option><option value="family">Family</option>
      </select></label>
    </div>
    {!food && !optionsError && <p role="status">Loading customization options…</p>}
    {optionsError && <p className="text-zinc-600">{optionsError}</p>}
    {food && food.customizations.length > 0 && <fieldset className="space-y-1">
      <legend>Customizations</legend>
      {food.customizations.map((option) => <label className="block" key={option.id}>
        <input className="mr-2" type="checkbox" checked={option.is_required || checked.includes(option.id)} disabled={option.is_required}
          onChange={(event) => setChecked(event.target.checked ? [...checked, option.id] : checked.filter((id) => id !== option.id))} />{option.name}
      </label>)}
    </fieldset>}
    <div className="flex gap-3"><button className="text-blue-700" disabled={busy || (!food && !optionsError)}>Save item</button>
      <button type="button" onClick={() => setEditing(false)}>Close</button></div>
  </form>;
}
