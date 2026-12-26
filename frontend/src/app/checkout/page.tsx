"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, messageOf, type Fulfillment, type OrderInput, type OrderTotals, type PaymentMethod } from "@/lib/api";
import { money, saveCart, useCart, useUser } from "@/lib/shop";

export default function CheckoutPage() {
  const router = useRouter();
  const user = useUser();
  const cart = useCart();
  const [fulfillment, setFulfillment] = useState<Fulfillment>("pickup");
  const [address, setAddress] = useState("");
  const [method, setMethod] = useState<PaymentMethod>("pickup");
  const [quote, setQuote] = useState<{ request: string; totals: OrderTotals & { customization_cents: number } } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [deliveryEnabled, setDeliveryEnabled] = useState(false);
  const [featuresReady, setFeaturesReady] = useState(false);

  useEffect(() => {
    let active = true;
    api.publicFeatures().then((features) => {
      if (active) setDeliveryEnabled(features.delivery_enabled);
    }).catch(() => {
      if (active) setDeliveryEnabled(false);
    }).finally(() => {
      if (active) setFeaturesReady(true);
    });
    return () => { active = false; };
  }, []);

  if (user === undefined || !cart) return <p className="p-5" role="status">Loading checkout…</p>;
  if (!user || user.role !== "customer") {
    return <main className="p-5"><Link href="/login" className="text-blue-700">Sign in as a customer to check out</Link></main>;
  }
  if (cart.length === 0) return <main className="p-5">Your cart is empty. <Link href="/" className="text-blue-700">Browse the menu</Link></main>;

  const input: OrderInput = {
    items: cart.map(({ food, quantity, portion_size, customization_ids }) =>
      ({ food_id: food.id, quantity, portion_size, customization_ids })),
    pickup_delivery: fulfillment,
    delivery_address: fulfillment === "delivery" ? address.trim() : undefined,
    payment_method: method,
  };
  const request = JSON.stringify(input);
  const totals = quote?.request === request ? quote.totals : null;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (!totals) {
        setQuote({ request, totals: await api.quoteOrder(input) });
      } else {
        const order = await api.createOrder({ ...input, expected_total_cents: totals.total_cents });
        saveCart([]);
        router.push(`/tracking/${order.id}`);
      }
    } catch (err: unknown) {
      setQuote(null);
      setError(messageOf(err, "Checkout failed."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-xl p-5 text-zinc-900">
      <Link href="/cart" className="text-blue-700">Back to cart</Link>
      <h1 className="my-4 text-3xl font-bold">Checkout</h1>
      <form onSubmit={submit} className="space-y-4 rounded-lg border border-zinc-200 bg-white p-5">
        <fieldset disabled={busy} className="grid gap-4">
          <label className="grid gap-1">Fulfillment
            <select className="rounded border p-2" value={fulfillment} onChange={(event) => {
              const selected = event.target.value as Fulfillment;
              setFulfillment(selected);
              setMethod(selected === "pickup" ? "pickup" : "cod");
            }}>
              <option value="pickup">Pickup</option>
              {deliveryEnabled && <option value="delivery">Delivery</option>}
            </select>
          </label>
          {!featuresReady && <p role="status" className="text-sm text-zinc-600">Checking available fulfillment optionsâ€¦</p>}
          {featuresReady && !deliveryEnabled && <p className="text-sm text-amber-800">Delivery is unavailable for this launch. Pickup is available.</p>}
          {deliveryEnabled && fulfillment === "delivery" && <label className="grid gap-1">Delivery address
            <input required maxLength={500} autoComplete="street-address" className="rounded border p-2"
              value={address} onChange={(event) => setAddress(event.target.value)} />
          </label>}
          <label className="grid gap-1">Cash payment method
            <select className="rounded border p-2" value={method} onChange={(event) => setMethod(event.target.value as PaymentMethod)}>
              {fulfillment === "pickup" ? <option value="pickup">Cash at pickup</option> : <option value="cod">Cash on delivery</option>}
              <option value="advance_deposit">Advance cash deposit at the restaurant</option>
            </select>
          </label>
        </fieldset>
        {totals && <dl className="space-y-2 border-y py-3">
          {([["Dishes", totals.subtotal_cents - totals.customization_cents], ["Customizations", totals.customization_cents], ["Tax", totals.tax_cents],
            ["Delivery fee", totals.delivery_fee_cents], ["Total", totals.total_cents]] as const)
            .map(([label, amount]) => <div key={label} className="flex justify-between"><dt>{label}</dt><dd>{money(amount)}</dd></div>)}
        </dl>}
        {error && <p role="alert" className="text-red-700">{error}</p>}
        <button type="submit" disabled={busy} className="rounded bg-blue-600 px-4 py-2 text-white disabled:opacity-60">
          {busy ? "Please wait…" : totals ? "Place order" : "Review order total"}
        </button>
      </form>
    </main>
  );
}
