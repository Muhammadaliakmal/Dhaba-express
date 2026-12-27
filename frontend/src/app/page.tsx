"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { api, messageOf, type Food, type Portion, type PublicReview } from "@/lib/api";
import { formatDate, portionLabel } from "@/lib/format";
import { money, saveCart, useCart, useUser, type CartItem } from "@/lib/shop";
import { Alert, AppIcon, DishVisual, EmptyState, Notice, Skeleton, Stars } from "@/components/ui";

const PORTIONS: Portion[] = ["regular", "large", "family"];

function MenuCard({
  food,
  categoryName,
  add,
}: {
  food: Food;
  categoryName: string;
  add: (item: CartItem) => boolean;
}) {
  const [portion, setPortion] = useState<Portion>("regular");
  const [optional, setOptional] = useState<string[]>([]);
  const [feedback, setFeedback] = useState("");
  const [limitHit, setLimitHit] = useState(false);

  const selected = food.customizations.filter((option) => option.is_required || optional.includes(option.id));
  const unitPrice = food.price + selected.reduce((sum, option) => sum + option.price_delta, 0);

  function addToBag() {
    const ids = selected.map((option) => option.id);
    const ok = add({ food, quantity: 1, portion_size: portion, customization_ids: ids });
    setLimitHit(!ok);
    setFeedback(ok ? `Added ${food.name} (${portionLabel(portion)}) to your bag.` : "Cart limit reached — max 20 of one line or 50 lines.");
  }

  return (
    <article className="menu-card">
      <DishVisual
        name={food.name}
        badge={food.is_available ? `~${Math.max(1, Math.ceil(food.cook_seconds / 60))} min` : "Unavailable"}
      />
      <div className="menu-card-body">
        <div>
          <p className="menu-category">{categoryName}</p>
          <div className="menu-card-head">
            <h2 className="menu-card-name">{food.name}</h2>
            <span className="menu-price">{money(unitPrice)}</span>
          </div>
        </div>
        <p className="menu-desc">{food.description || "A house favourite, cooked fresh to order."}</p>

        {food.is_available ? (
          <>
            <div>
              <span className="menu-option-label" id={`portion-${food.id}`}>Portion</span>
              <div className="seg" role="group" aria-labelledby={`portion-${food.id}`}>
                {PORTIONS.map((value) => (
                  <button
                    key={value}
                    type="button"
                    aria-pressed={portion === value}
                    onClick={() => setPortion(value)}
                  >
                    {portionLabel(value)}
                  </button>
                ))}
              </div>
            </div>

            {food.customizations.length > 0 && (
              <fieldset>
                <legend className="menu-option-label">Make it yours</legend>
                <div className="check-pills">
                  {food.customizations.map((option) => {
                    const checked = option.is_required || optional.includes(option.id);
                    return (
                      <label className="check-pill" key={option.id}>
                        <input
                          type="checkbox"
                          checked={checked}
                          disabled={option.is_required}
                          readOnly={option.is_required}
                          onChange={(event) => setOptional(event.target.checked
                            ? [...optional, option.id]
                            : optional.filter((id) => id !== option.id))}
                        />
                        {checked && <span aria-hidden="true">✓</span>}
                        {option.name}
                        {option.price_delta !== 0 && (
                          <span className="pill-price">
                            {option.price_delta > 0 ? "+" : "−"}{money(Math.abs(option.price_delta))}
                          </span>
                        )}
                      </label>
                    );
                  })}
                </div>
                <p className="field-hint mt-1">
                  {food.customizations.some((option) => option.is_required)
                    ? "✓ marks required choices, already included."
                    : "Tap any extras you would like."}
                </p>
              </fieldset>
            )}

            <div className="menu-buy">
              <button type="button" className="btn btn-primary" onClick={addToBag}>
                <span aria-hidden="true">＋</span> Add to bag · {money(unitPrice)}
              </button>
              <p aria-live="polite" className={`card-feedback${limitHit ? " is-limit" : ""}`}>
                {feedback || " "}
              </p>
            </div>
          </>
        ) : (
          <Notice tone="amber">This dish is unavailable right now. Check back soon.</Notice>
        )}
      </div>
    </article>
  );
}

export default function HomePage() {
  const user = useUser();
  const cart = useCart();
  const [foods, setFoods] = useState<Food[] | null>(null);
  const [categories, setCategories] = useState<Array<{ id: string; name: string }>>([]);
  const [category, setCategory] = useState("");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [retryKey, setRetryKey] = useState(0);
  const [reviews, setReviews] = useState<PublicReview[] | null>(null);
  const [reviewError, setReviewError] = useState("");
  const [reviewRetryKey, setReviewRetryKey] = useState(0);

  useEffect(() => {
    let active = true;
    Promise.all([api.getFoods({ available_only: false }), api.getCategories()])
      .then(([menu, groups]) => {
        if (!active) return;
        setFoods(menu);
        setCategories(groups);
        setError("");
      })
      .catch((err: unknown) => {
        if (active) setError(messageOf(err, "The menu could not be loaded."));
      });
    return () => { active = false; };
  }, [retryKey]);

  useEffect(() => {
    let active = true;
    api.publicReviews().then((result) => {
      if (active) { setReviews(result); setReviewError(""); }
    }).catch((err: unknown) => {
      if (active) setReviewError(messageOf(err, "Customer reviews could not be loaded."));
    });
    return () => { active = false; };
  }, [reviewRetryKey]);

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

  const categoryNames = useMemo(() => new Map(categories.map((group) => [group.id, group.name])), [categories]);

  const visibleFoods = useMemo(() => {
    const term = query.trim().toLowerCase();
    return (foods ?? []).filter((food) => {
      if (category && food.category_id !== category) return false;
      if (!term) return true;
      return `${food.name} ${food.description ?? ""} ${categoryNames.get(food.category_id) ?? ""}`.toLowerCase().includes(term);
    });
  }, [foods, category, query, categoryNames]);

  const categoryCounts = useMemo(() => {
    const counts = new Map<string, number>();
    for (const food of foods ?? []) counts.set(food.category_id, (counts.get(food.category_id) ?? 0) + 1);
    return counts;
  }, [foods]);

  const cartCount = cart?.reduce((total, item) => total + item.quantity, 0) ?? 0;
  const cartSubtotal = cart?.reduce((total, item) => total
    + item.quantity * (item.food.price + (item.food.customizations ?? [])
      .filter((option) => item.customization_ids.includes(option.id))
      .reduce((sum, option) => sum + option.price_delta, 0)), 0) ?? 0;
  const filtering = Boolean(category || query.trim());
  const signedInCustomer = user?.role === "customer";
  const featuredFoods = (foods ?? []).filter((food) => food.is_available).slice(0, 3);

  function clearFilters() {
    setCategory("");
    setQuery("");
  }

  return (
    <main className="storefront">
      <div className="page-shell page-shell-wide">
        <section className="storefront-hero mb-8" aria-labelledby="hero-title">
          <div className="hero-layout">
            <div>
              <span className="hero-badge"><span className="dot" aria-hidden="true" />Made fresh · served warm</span>
              <h1 id="hero-title" className="hero-title">Your favourite dhaba, just a <em>few taps</em> away.</h1>
              <p className="hero-copy">
                Choose your meal, make it yours, and order for pickup. Follow every step from the stove to your hands.
              </p>
              <div className="hero-actions">
                <a className="btn btn-lg btn-amber hero-menu-link" href="#menu">Explore the menu <span aria-hidden="true">↓</span></a>
                {signedInCustomer
                  ? <Link className="btn btn-lg hero-secondary" href="/orders">My orders</Link>
                  : <Link className="btn btn-lg hero-secondary" href="/login">{user ? "Staff sign in" : "Sign in to order"}</Link>}
              </div>
              <ul className="hero-points">
                <li><span className="dot" aria-hidden="true" />Cooked to order</li>
                <li><span className="dot" aria-hidden="true" />Customise every dish</li>
                <li><span className="dot" aria-hidden="true" />Live order tracking</li>
              </ul>
            </div>
            <div className="hero-art">
              <Image
                className="hero-photo"
                src="/images/dhaba-hero.png"
                alt="Pakistani chicken karahi, naan, chutney and onion served for sharing"
                fill
                priority
                sizes="(max-width: 720px) 100vw, 38vw"
              />
              <span className="hero-tag"><strong>Fresh</strong> off the stove</span>
            </div>
          </div>
        </section>

        {featuredFoods.length > 0 && (
          <section className="featured-section mb-10" aria-labelledby="featured-heading">
            <div className="section-intro">
              <div>
                <p className="eyebrow">Fresh from our kitchen</p>
                <h2 id="featured-heading" className="section-title">Featured from the menu</h2>
                <p className="section-copy">A few dishes to get you started. See the full menu for every available choice.</p>
              </div>
              <a className="link" href="#menu">View full menu</a>
            </div>
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {featuredFoods.map((food) => (
                <MenuCard key={`featured-${food.id}`} food={food} categoryName={categoryNames.get(food.category_id) ?? "From the kitchen"} add={add} />
              ))}
            </div>
          </section>
        )}

        <section id="menu" aria-labelledby="menu-heading">
          <div className="menu-toolbar">
            <div>
              <p className="eyebrow">From our kitchen</p>
              <h2 id="menu-heading" className="mt-1 text-2xl font-extrabold tracking-tight sm:text-3xl">Explore the menu</h2>
              <p className="mt-1 text-sm text-muted">Pick a portion and any extras before adding a dish.</p>
            </div>
            <label className="search-box">
              <span className="sr-only">Search the menu</span>
              <AppIcon name="search" className="search-icon" />
              <input
                type="search"
                placeholder="Search dishes…"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
              {query && (
                <button type="button" className="search-clear" aria-label="Clear search" onClick={() => setQuery("")}>×</button>
              )}
            </label>
          </div>

          <div className="chip-row mb-4" role="group" aria-label="Filter by category">
            <button type="button" className="chip" aria-pressed={category === ""} onClick={() => setCategory("")}>
              All dishes <span className="chip-count">{foods?.length ?? 0}</span>
            </button>
            {categories.map((group) => (
              <button
                key={group.id}
                type="button"
                className="chip"
                aria-pressed={category === group.id}
                onClick={() => setCategory(group.id)}
              >
                {group.name} <span className="chip-count">{categoryCounts.get(group.id) ?? 0}</span>
              </button>
            ))}
          </div>

          {error && (
            <div className="mb-4 grid gap-2 justify-items-start">
              <Alert>The menu could not be loaded. {error}</Alert>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => { setError(""); setFoods(null); setRetryKey((key) => key + 1); }}>
                Try again
              </button>
            </div>
          )}

          {!error && !foods && (
            <>
              <p role="status" className="loading-row mb-4"><span className="spinner" aria-hidden="true" />Loading the menu…</p>
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3" aria-hidden="true">
                {[0, 1, 2, 3, 4, 5].map((index) => (
                  <div className="menu-card" key={index}>
                    <Skeleton className="h-32 w-full" />
                    <div className="menu-card-body">
                      <Skeleton className="h-3 w-20" />
                      <Skeleton className="h-5 w-2/3" />
                      <Skeleton className="h-3 w-full" />
                      <Skeleton className="h-3 w-4/5" />
                      <Skeleton className="h-10 w-full" />
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}

          {foods && (
            <p className="menu-count" role="status">
              Showing {visibleFoods.length} of {foods.length} {foods.length === 1 ? "dish" : "dishes"}
              {query.trim() ? ` for “${query.trim()}”` : ""}
            </p>
          )}

          {foods && visibleFoods.length === 0 && (
            <EmptyState icon="dish" title={filtering ? "No dishes match your filters" : "The menu is being prepared"}>
              <p>{filtering ? "Try a different keyword or pick another category." : "Please check back shortly — the kitchen is updating today's dishes."}</p>
              {filtering && (
                <button type="button" className="btn btn-primary" onClick={clearFilters}>Show all dishes</button>
              )}
            </EmptyState>
          )}

          {visibleFoods.length > 0 && (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {visibleFoods.map((food) => (
                <MenuCard
                  key={food.id}
                  food={food}
                  categoryName={categoryNames.get(food.category_id) ?? "From the kitchen"}
                  add={add}
                />
              ))}
            </div>
          )}
        </section>

        <section className="restaurant-story my-12" aria-labelledby="story-heading">
          <div className="story-mark" aria-hidden="true">D</div>
          <div>
            <p className="eyebrow">A little about us</p>
            <h2 id="story-heading" className="section-title">Comfort food, made with care.</h2>
            <p className="section-copy">Dhaba Express brings familiar desi favourites to your table, cooked fresh to order and made your way. Choose your portion, add the extras you like, and collect your meal when it is ready.</p>
            <ul className="story-points">
              <li><AppIcon name="check" />Prepared by the kitchen after your order</li>
              <li><AppIcon name="check" />Pickup with cash payment</li>
              <li><AppIcon name="check" />Track updates from confirmed staff actions</li>
            </ul>
          </div>
        </section>

        <section className="home-reviews mb-12" aria-labelledby="reviews-heading">
          <div className="section-intro">
            <div>
              <p className="eyebrow">From completed orders</p>
              <h2 id="reviews-heading" className="section-title">Verified customer reviews</h2>
            </div>
            <Link className="link" href="/reviews">Read all reviews</Link>
          </div>
          {reviewError && <div className="review-load-error"><Alert>Reviews could not be loaded. {reviewError}</Alert><button type="button" className="btn btn-secondary btn-sm" onClick={() => { setReviewError(""); setReviewRetryKey((key) => key + 1); }}>Try again</button></div>}
          {!reviews && !reviewError && <p role="status" className="loading-row"><span className="spinner" aria-hidden="true" />Loading customer reviews…</p>}
          {reviews?.length === 0 && <EmptyState icon="star" title="No published reviews yet"><p>Reviews appear here after customers complete an order and share their experience.</p></EmptyState>}
          {!!reviews?.length && <div className="review-grid">
            {reviews.slice(0, 3).map((review, index) => <article className="review-card panel" key={`${review.created_at}-${index}`}>
              <Stars rating={review.rating} />
              <p className="review-comment">{review.comment || "A customer left a rating for their completed order."}</p>
              <p className="review-date">Verified order · {formatDate(review.created_at)}</p>
            </article>)}
          </div>}
        </section>
      </div>

      {cartCount > 0 && (
        <div className="cart-dock" role="region" aria-label="Shopping bag summary">
          <div className="cart-dock-meta">
            <strong>{cartCount} {cartCount === 1 ? "item" : "items"} in your bag</strong>
            <span>Subtotal {money(cartSubtotal)} · pay cash</span>
          </div>
          <Link href="/cart" className="btn btn-amber btn-sm">View bag →</Link>
        </div>
      )}
    </main>
  );
}
