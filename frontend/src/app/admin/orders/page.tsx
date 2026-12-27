"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, messageOf, type Order } from "@/lib/api";
import {
  FINAL_ORDER_STATUSES, formatDateTime, orderStatusTone, paymentLabel, paymentTone,
  portionLabel, statusLabel,
} from "@/lib/format";
import { money, useUser } from "@/lib/shop";
import { Alert, AppIcon, EmptyState, LoadingBlock, PageHeader, Skeleton, StatusBadge } from "@/components/ui";

type Filter = "all" | "active" | "completed" | "cancelled";

const FILTER_LABELS: Record<Filter, string> = {
  all: "All orders",
  active: "Active",
  completed: "Completed",
  cancelled: "Cancelled / rejected",
};

function matchesFilter(order: Order, filter: Filter) {
  if (filter === "all") return true;
  if (filter === "active") return !FINAL_ORDER_STATUSES.includes(order.status);
  if (filter === "completed") return ["delivered", "picked_up"].includes(order.status);
  return ["cancelled", "rejected"].includes(order.status);
}

export default function AdminOrdersPage() {
  const user = useUser();
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState("");
  const [filter, setFilter] = useState<Filter>("all");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (user?.role !== "admin") return;
    let active = true;
    api.getAdminOrders().then((data) => {
      if (active) { setOrders(data); setError(""); }
    }).catch((err: unknown) => {
      if (active) setError(messageOf(err, "Could not load orders."));
    });
    return () => { active = false; };
  }, [user?.id, user?.role, reloadKey]);

  async function update(order: Order, action: string) {
    const shortId = order.id.slice(0, 8);
    const prompt = action === "cash"
      ? `Confirm ${money(order.total_cents)} in cash has been received for order #${shortId}?`
      : action === "cancelled"
        ? `Cancel order #${shortId}? Reserved ingredients will be released where possible.`
        : action === "rejected"
          ? `Reject order #${shortId}? Use this when the restaurant cannot fulfil the order.`
          : `Mark order #${shortId} as “${statusLabel(action)}”?`;
    if (!window.confirm(prompt)) return;
    setBusyId(`${order.id}:${action}`);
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
      setBusyId("");
    }
  }

  function reload() {
    setError("");
    setReloadKey((key) => key + 1);
  }

  if (user === undefined) {
    return (
      <main className="page-shell">
        <PageHeader eyebrow="Administration" title="Manage orders" />
        <LoadingBlock label="Loading session…" />
      </main>
    );
  }

  if (user?.role !== "admin") {
    return (
      <main className="page-shell page-shell-narrow">
        <PageHeader eyebrow="Administration" title="Manage orders" back={{ href: "/login", label: "Sign in" }} />
        <div className="panel">
          <EmptyState icon="dish" title="Administrator sign in required">
            <p>
              {user
                ? "You are signed in with a different account. Sign out from the header, then sign in with an administrator account."
                : "Sign in with an administrator account to manage customer orders."}
            </p>
            {!user
              ? <Link className="btn btn-primary" href="/login?next=/admin/orders">Administrator sign in</Link>
              : <Link className="btn btn-secondary" href={user.role === "kitchen_staff" ? "/kitchen" : "/"}>Go back</Link>}
          </EmptyState>
        </div>
      </main>
    );
  }

  const counts: Record<Filter, number> = {
    all: orders?.length ?? 0,
    active: orders?.filter((order) => matchesFilter(order, "active")).length ?? 0,
    completed: orders?.filter((order) => matchesFilter(order, "completed")).length ?? 0,
    cancelled: orders?.filter((order) => matchesFilter(order, "cancelled")).length ?? 0,
  };
  const visible = (orders ?? []).filter((order) => matchesFilter(order, filter));

  return (
    <main className="page-shell">
      <PageHeader
        eyebrow="Administration"
        title="Manage orders"
        subtitle="Move ready orders to pickup or delivery, confirm cash, and handle cancellations or rejections."
        back={{ href: "/admin", label: "Admin dashboard" }}
        actions={
          <>
            <Link className="btn btn-secondary btn-sm" href="/kitchen/cash"><AppIcon name="cash" />Cash desk</Link>
            <button type="button" className="btn btn-secondary btn-sm" onClick={reload}>↻ Refresh</button>
          </>
        }
      />

      <div className="chip-row mb-4" role="group" aria-label="Filter orders by stage">
        {(Object.keys(FILTER_LABELS) as Filter[]).map((key) => (
          <button
            key={key}
            type="button"
            className="chip"
            aria-pressed={filter === key}
            onClick={() => setFilter(key)}
          >
            {FILTER_LABELS[key]} <span className="chip-count">{counts[key]}</span>
          </button>
        ))}
      </div>

      {error && (
        <div className="mb-4 grid justify-items-start gap-2">
          <Alert>{error}</Alert>
          <button type="button" className="btn btn-secondary btn-sm" onClick={reload}>Try again</button>
        </div>
      )}

      {!orders && !error && (
        <>
          <p role="status" className="loading-row mb-4"><span className="spinner" aria-hidden="true" />Loading orders…</p>
          <div className="grid gap-4" aria-hidden="true">
            {[0, 1, 2].map((index) => (
              <div className="panel order-card" key={index}>
                <Skeleton className="h-5 w-52" />
                <Skeleton className="h-3 w-72" />
                <Skeleton className="h-3 w-full" />
                <Skeleton className="h-9 w-44" />
              </div>
            ))}
          </div>
        </>
      )}

      {orders && visible.length === 0 && (
        <EmptyState icon="dish" title={orders.length === 0 ? "No orders yet" : "No orders in this view"}>
          <p>
            {orders.length === 0
              ? "When customers check out, their orders will appear here for you to manage."
              : "Try another stage filter — active orders need the most attention."}
          </p>
          {orders.length > 0 && (
            <button type="button" className="btn btn-secondary" onClick={() => setFilter("all")}>Show all orders</button>
          )}
        </EmptyState>
      )}

      {visible.length > 0 && (
        <ul className="grid gap-4">
          {visible.map((order) => {
            const canCancel = !FINAL_ORDER_STATUSES.includes(order.status);
            const next = order.status === "ready"
              ? (order.pickup_delivery === "delivery" ? "out_for_delivery" : "picked_up")
              : order.status === "out_for_delivery" ? "delivered" : null;
            const canConfirmCash = Boolean(order.payment_status)
              && order.payment_status !== "paid"
              && !["cancelled", "rejected"].includes(order.status);
            const busy = busyId.startsWith(`${order.id}:`);
            return (
              <li key={order.id} className="panel order-card">
                <div className="order-head">
                  <div>
                    <p className="order-id">Order #{order.id.slice(0, 8)}</p>
                    <div className="order-meta">
                      <StatusBadge tone={orderStatusTone(order.status)}>{statusLabel(order.status)}</StatusBadge>
                      <span title={order.id}>{formatDateTime(order.created_at)}</span>
                      <span><AppIcon name={order.pickup_delivery === "delivery" ? "dish" : "receipt"} /> {order.pickup_delivery === "delivery" ? "Delivery" : "Pickup"}</span>
                      {order.payment_status && (
                        <StatusBadge tone={paymentTone(order.payment_status)}>{paymentLabel(order.payment_status)}</StatusBadge>
                      )}
                    </div>
                  </div>
                  <p className="m-0 text-lg font-extrabold tracking-tight">{money(order.total_cents)}</p>
                </div>

                <ul className="order-items">
                  {order.items.map((item) => (
                    <li key={item.id} className="order-item-row">
                      <span>
                        <span className="font-bold">{item.quantity} ×</span>{" "}
                        <span className="order-item-name">{item.food_name}</span>{" "}
                        <span className="mini-tag">{portionLabel(item.portion_size)} portion</span>
                        {item.customization_names?.length ? (
                          <span className="order-item-opts mt-1 block">{item.customization_names.join(" · ")}</span>
                        ) : null}
                      </span>
                      <span className="font-semibold">{money(item.subtotal_cents)}</span>
                    </li>
                  ))}
                </ul>

                {order.delivery_address && (
                  <p className="m-0 rounded-xl bg-[var(--paper-deep)] px-3 py-2 text-sm text-ink-soft">
                    <p className="field-hint"><AppIcon name="dish" /> <strong>Deliver to:</strong> {order.delivery_address}</p>
                  </p>
                )}

                <div className="order-meta">
                  <span>Subtotal {money(order.subtotal_cents)}</span>
                  <span>Tax {money(order.tax_cents)}</span>
                  {order.delivery_fee_cents > 0 && <span>Delivery {money(order.delivery_fee_cents)}</span>}
                  <span className="break-all text-xs opacity-70">Ref {order.id}</span>
                </div>

                <div className="order-actions">
                  {canConfirmCash && (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={busyId !== ""}
                      onClick={() => void update(order, "cash")}
                    >
                      {busyId === `${order.id}:cash` ? "Confirming…" : "Confirm cash received"}
                    </button>
                  )}
                  {next && (
                    <button
                      type="button"
                      className="btn btn-amber btn-sm"
                      disabled={busyId !== ""}
                      onClick={() => void update(order, next)}
                    >
                      {busyId === `${order.id}:${next}` ? "Updating…" : `Mark ${statusLabel(next).toLowerCase()}`}
                    </button>
                  )}
                  {canCancel && (
                    <>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        disabled={busyId !== ""}
                        onClick={() => void update(order, "cancelled")}
                      >
                        {busyId === `${order.id}:cancelled` ? "Cancelling…" : "Cancel"}
                      </button>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        disabled={busyId !== ""}
                        onClick={() => void update(order, "rejected")}
                      >
                        {busyId === `${order.id}:rejected` ? "Rejecting…" : "Reject"}
                      </button>
                    </>
                  )}
                  {!canCancel && !busy && (
                    <span className="field-hint">No further actions — this order is finalized.</span>
                  )}
                  {order.payment_status === "verified" && (
                    <Link className="link-quiet text-sm" href="/kitchen/cash">Reconcile in cash desk →</Link>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </main>
  );
}
