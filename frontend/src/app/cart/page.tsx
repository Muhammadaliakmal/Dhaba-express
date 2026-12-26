"use client";

import Link from "next/link";
import { lineTotal, money, saveCart, useCart } from "@/lib/shop";

export default function CartPage() {
  const cart = useCart();

  return (
    <main className="mx-auto max-w-3xl p-5 text-zinc-900">
      <Link href="/" className="text-blue-700">Back to menu</Link>
      <h1 className="my-4 text-3xl font-bold">Your cart</h1>
      {!cart && <p role="status">Loading cart…</p>}
      {cart?.length === 0 && <div className="empty-state"><h2 className="font-semibold">Your cart is waiting for something good.</h2><p>Browse the menu and add a dish to get started.</p><Link href="/">Browse the menu</Link></div>}
      {!!cart?.length && (
        <>
          <ul className="divide-y rounded-lg border border-zinc-200 bg-white px-4">
            {cart.map((item, index) => (
              <li key={index} className="flex flex-wrap justify-between gap-3 py-4">
                <div>
                  <p className="font-medium">{item.food.name}</p>
                  <p className="text-sm text-zinc-600">{item.portion_size}</p>
                  <p className="text-sm text-zinc-600">
                    {(item.food.customizations ?? []).filter((option) => item.customization_ids.includes(option.id)).map((option) => option.name).join(", ")}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-3">
                  <label className="text-sm">Quantity
                    <select className="ml-2 rounded border border-zinc-200 p-1" value={item.quantity}
                      onChange={(event) => saveCart(cart.map((line, i) => i === index
                        ? { ...line, quantity: Number(event.target.value) } : line))}>
                      {Array.from({ length: 20 }, (_, i) => <option key={i + 1}>{i + 1}</option>)}
                    </select>
                  </label>
                  <p>{money(lineTotal(item))}</p>
                  <button type="button" className="text-red-700" onClick={() => saveCart(cart.filter((_, i) => i !== index))}
                    aria-label={`Remove ${item.food.name}`}>Remove</button>
                </div>
              </li>
            ))}
          </ul>
          <p className="mt-4 font-semibold">Subtotal {money(cart.reduce((sum, item) => sum + lineTotal(item), 0))}</p>
          <Link href="/checkout" className="mt-4 inline-block rounded bg-blue-600 px-4 py-2 text-white">Checkout</Link>
        </>
      )}
    </main>
  );
}
