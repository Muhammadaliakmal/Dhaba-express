"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, messageOf, type Food, type Portion } from "@/lib/api";
import { money, saveCart, signOut, useCart, useUser, type CartItem } from "@/lib/shop";

function MenuCard({ food, add }: { food: Food; add: (item: CartItem) => boolean }) {
  const [portion, setPortion] = useState<Portion>("regular");
  const [optional, setOptional] = useState<string[]>([]);
  const [feedback, setFeedback] = useState("");

  return (
    <article className="rounded-xl bg-white p-5 shadow-sm border border-zinc-200">
      <div className="flex justify-between gap-3">
        <h2 className="text-lg font-semibold">{food.name}</h2>
        <span className="font-semibold whitespace-nowrap">{money(food.price)}</span>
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
  const user = useUser();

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
    <main className="min-h-screen bg-zinc-50 text-zinc-900">
      <nav className="border-b bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-4">
          <Link href="/" className="text-xl font-bold">Dhaba Express</Link>
          <div className="flex flex-wrap items-center gap-4 text-sm">
            <Link href="/reviews">Reviews</Link>
            {user ? (
              <>
                {user.role === "customer" && <><Link href="/orders">My orders</Link><Link href="/support">Support</Link></>}
                {user.role === "admin" && <Link href="/admin">Admin</Link>}
                {user.role === "kitchen_staff" && <Link href="/kitchen">Kitchen</Link>}
                <Link href="/notifications">Inbox</Link><Link href="/profile">Profile</Link>
                <button onClick={signOut}>Sign out</button>
              </>
            ) : <><Link href="/login">Sign in</Link><Link href="/register">Sign up</Link></>}
            <Link href="/cart" className="font-semibold text-blue-700">
              Cart ({cart?.reduce((sum, item) => sum + item.quantity, 0) ?? 0})
            </Link>
          </div>
        </div>
      </nav>
      <div className="mx-auto max-w-6xl px-4 py-8">
        <h1 className="mb-4 text-3xl font-bold">Menu</h1>
        <label className="mb-5 block text-sm font-medium">Category
          <select value={category} className="ml-2 rounded border border-zinc-300 bg-white p-2"
            onChange={(event) => setCategory(event.target.value)}>
            <option value="">All categories</option>
            {categories.map((group) => <option key={group.id} value={group.id}>{group.name}</option>)}
          </select>
        </label>
        {error && <p role="alert" className="text-red-700">{error}</p>}
        {!error && !foods && <p role="status">Loading menu…</p>}
        {visibleFoods?.length === 0 && <p>No menu items in this category.</p>}
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {visibleFoods?.map((food) => <MenuCard key={food.id} food={food} add={add} />)}
        </div>
      </div>
    </main>
  );
}
