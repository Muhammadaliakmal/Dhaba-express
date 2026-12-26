"use client";

import { useEffect, useState } from "react";
import { api, messageOf, type Food, type Portion } from "@/lib/api";
import { money, saveCart, useCart, type CartItem } from "@/lib/shop";

function MenuCard({ food, add }: { food: Food; add: (item: CartItem) => boolean }) {
  const [portion, setPortion] = useState<Portion>("regular");
  const [optional, setOptional] = useState<string[]>([]);
  const [feedback, setFeedback] = useState("");

  return (
    <article className="menu-card rounded-xl bg-white p-5 shadow-sm border border-zinc-200">
      <div className="flex justify-between gap-3">
        <h2 className="text-lg font-semibold">{food.name}</h2>
        <span className="menu-price font-semibold whitespace-nowrap">{money(food.price)}</span>
      </div>
      <p className="mt-2 text-zinc-600">{food.description}</p>
      {food.is_available ? (
        <>
          <label className="mt-3 block text-sm font-medium">
            Portion
            <select className="ml-2 rounded border border-zinc-300 p-1" value={portion}
              onChange={(event) => setPortion(event.target.value as Portion)}>
              <option value="regular">Regular</option><option value="large">Large</option>
              <option value="family">Family</option>
            </select>
          </label>
          {food.customizations.length > 0 && (
            <fieldset className="mt-3 space-y-1 text-sm">
              <legend className="font-medium">Customizations</legend>
              {food.customizations.map((option) => (
                <label key={option.id} className="block">
                  <input type="checkbox" className="mr-2" disabled={option.is_required}
                    checked={option.is_required || optional.includes(option.id)}
                    onChange={(event) => setOptional(event.target.checked
                      ? [...optional, option.id] : optional.filter((id) => id !== option.id))} />
                  {option.name}{option.price_delta !== 0 && ` (${money(option.price_delta)})`}
                  {option.is_required && " (required)"}
                </label>
              ))}
            </fieldset>
          )}
          <button type="button" className="mt-4 w-full rounded bg-blue-600 p-2 text-white hover:bg-blue-700"
            onClick={() => {
              const ids = food.customizations.filter((option) => option.is_required || optional.includes(option.id)).map((option) => option.id);
              setFeedback(add({ food, quantity: 1, portion_size: portion, customization_ids: ids })
                ? "Added to cart" : "Cart quantity limit reached");
            }}>Add to cart</button>
          <p aria-live="polite" className="mt-1 text-sm text-zinc-600">{feedback}</p>
        </>
      ) : <p className="mt-3 text-sm text-red-700">Unavailable</p>}
    </article>
  );
}

export default function HomePage() {
  const [foods, setFoods] = useState<Food[] | null>(null);
  const [categories, setCategories] = useState<Array<{ id: string; name: string }>>([]);
  const [category, setCategory] = useState("");
  const [error, setError] = useState("");
  const cart = useCart();

  useEffect(() => {
    let active = true;
    Promise.all([api.getFoods({ available_only: false }), api.getCategories()])
      .then(([menu, groups]) => { if (active) { setFoods(menu); setCategories(groups); } })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "The menu could not be loaded.")); });
    return () => { active = false; };
  }, []);

  function add(item: CartItem) {
    const items = cart ?? [];
    const match = items.findIndex((line) => line.food.id === item.food.id
      && line.portion_size === item.portion_size
      && line.customization_ids.join(",") === item.customization_ids.join(","));
    if ((match >= 0 && items[match].quantity >= 20) || (match < 0 && items.length >= 50)) return false;
    saveCart(match === -1 ? [...items, item] : items.map((line, index) =>
      index === match ? { ...line, quantity: line.quantity + 1 } : line));
    return true;
  }

  const visibleFoods = foods?.filter((food) => !category || food.category_id === category);
  return (
    <main className="storefront min-h-screen text-zinc-900">
      <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-9">
        <section className="storefront-hero mb-8 overflow-hidden rounded-3xl px-5 py-8 sm:px-9 sm:py-10">
          <div className="relative z-10 max-w-2xl">
            <p className="mb-2 text-xs font-bold uppercase tracking-[0.2em] text-amber-200">Made fresh, served with warmth</p>
            <h1 className="max-w-xl text-3xl font-bold tracking-tight text-white sm:text-5xl">Your favourite dhaba, just a few taps away.</h1>
            <p className="mt-3 max-w-lg text-sm leading-6 text-emerald-50 sm:text-base">Choose your meal, make it yours, and order for pickup.</p>
            <a className="hero-menu-link mt-5 inline-flex rounded-full px-5 py-2.5 text-sm font-bold" href="#menu">Explore the menu <span aria-hidden="true">&darr;</span></a>
          </div>
        </section>
        <section id="menu" aria-labelledby="menu-heading">
          <div className="menu-section-heading mb-5 flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-amber-800">From our kitchen</p>
              <h2 id="menu-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">Explore the menu</h2>
              <p className="mt-1 text-sm text-zinc-600">Pick a portion and any extras before adding a dish.</p>
            </div>
            <label className="grid min-w-48 gap-1 text-sm font-semibold">Filter by category
              <select value={category} className="rounded border border-zinc-300 bg-white px-3 py-2.5"
                onChange={(event) => setCategory(event.target.value)}>
                <option value="">All categories</option>
                {categories.map((group) => <option key={group.id} value={group.id}>{group.name}</option>)}
              </select>
            </label>
          </div>
        {error && <p role="alert" className="text-red-700">{error}</p>}
        {!error && !foods && <p role="status">Loading menu…</p>}
        {visibleFoods?.length === 0 && <div className="empty-state"><p>No menu items in this category.</p><button type="button" onClick={() => setCategory("")}>Show all dishes</button></div>}
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {visibleFoods?.map((food) => <MenuCard key={food.id} food={food} add={add} />)}
        </div>
        </section>
      </div>
    </main>
  );
}
