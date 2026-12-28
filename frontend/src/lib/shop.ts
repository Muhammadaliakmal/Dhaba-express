"use client";

import { useSyncExternalStore } from "react";
import type { Food, Portion, User } from "./api";

export interface CartItem {
  food: Food;
  quantity: number;
  portion_size: Portion;
  customization_ids: string[];
}

const cartKey = "dhaba_cart";
const storageEvent = "dhaba-storage";

function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  window.addEventListener(storageEvent, callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener(storageEvent, callback);
  };
}

function readCart() {
  return localStorage.getItem(cartKey) || "[]";
}

function readUser() {
  return localStorage.getItem("access_token") ? localStorage.getItem("user") : null;
}

export function useCart(): CartItem[] | null {
  const raw = useSyncExternalStore(subscribe, readCart, () => null);
  try {
    return raw === null ? null : JSON.parse(raw) as CartItem[];
  } catch {
    return [];
  }
}

export function useUser(): User | null | undefined {
  const raw = useSyncExternalStore<string | null | undefined>(subscribe, readUser, () => undefined);
  try {
    return typeof raw === "string" ? JSON.parse(raw) as User : raw;
  } catch {
    return null;
  }
}

export function saveCart(items: CartItem[]) {
  localStorage.setItem(cartKey, JSON.stringify(items));
  window.dispatchEvent(new Event(storageEvent));
}

export function signOut() {
  for (const key of ["user", "access_token", "refresh_token"]) localStorage.removeItem(key);
  window.dispatchEvent(new Event(storageEvent));
}

export function saveSession(session: { access_token: string; refresh_token: string; user: User }) {
  localStorage.setItem("access_token", session.access_token);
  localStorage.setItem("refresh_token", session.refresh_token);
  localStorage.setItem("user", JSON.stringify(session.user));
  window.dispatchEvent(new Event(storageEvent));
}

const portionPriceHalves: Record<Portion, number> = { regular: 2, large: 3, family: 4 };

export function unitPrice(food: Food, portion: Portion, selectedIds: readonly string[]) {
  const base = Math.round(food.price * portionPriceHalves[portion] / 2);
  const extras = (food.customizations ?? [])
    .filter((extra) => selectedIds.includes(extra.id))
    .reduce((sum, extra) => sum + extra.price_delta, 0);
  return base + extras;
}

export function lineTotal(item: CartItem) {
  return item.quantity * unitPrice(item.food, item.portion_size, item.customization_ids);
}

const currency = new Intl.NumberFormat("en-PK", {
  style: "currency",
  currency: "PKR",
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});
export const money = (amount: number) => currency.format(amount / 100);
