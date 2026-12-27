"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, messageOf, type KitchenOrder, type KitchenStatus } from "@/lib/api";
import { formatDateTime, orderStatusTone, portionLabel, statusLabel, timeAgo } from "@/lib/format";
import { useUser } from "@/lib/shop";
import { Alert, AppIcon, EmptyState, LoadingBlock, Notice, PageHeader, StatusBadge } from "@/components/ui";

type KitchenData = { waiting: KitchenOrder[]; active: KitchenOrder[]; status: KitchenStatus; checkedAt: number };

async function loadKitchen(): Promise<KitchenData> {
  const [waiting, active, status] = await Promise.all([
    api.getKitchenQueue(), api.getActiveKitchenOrders(), api.getKitchenStatus(),
  ]);
  return { waiting, active, status, checkedAt: Date.now() };
}

export default function KitchenDashboardPage() {
  const user = useUser();
  const isStaff = user?.role === "kitchen_staff";
  const [data, setData] = useState<KitchenData | null>(null);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState("");
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    if (!isStaff) return;
    let active = true;
    const tick = () => {
      loadKitchen().then((result) => {
        if (active) { setData(result); setError(""); }
      }).catch((err: unknown) => {
        if (active) setError(messageOf(err, "Could not load the kitchen queue."));
      });
    };
    void tick();
    const timer = setInterval(tick, 10000);
    return () => { active = false; clearInterval(timer); };
  }, [isStaff]);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      setData(await loadKitchen());
      setError("");
    } catch (err: unknown) {
      setError(messageOf(err, "Could not refresh the kitchen queue."));
    } finally {
      setRefreshing(false);
    }
  }, []);

  async function advance(order: KitchenOrder) {
    setBusyId(order.id);
    setError("");
    try {
      if (order.status === "waiting") await api.startPreparing(order.id);
      else await api.updateKitchenOrderStatus(order.id, order.status === "preparing" ? "cooked" : "ready");
      setData(await loadKitchen());
    } catch (err: unknown) {
      setError(messageOf(err, "Could not update order."));
    } finally {
      setBusyId("");
    }
  }

  if (user === undefined) {
    return (
      <main className="page-shell">
        <PageHeader eyebrow="Service floor" title="Kitchen board" />
        <LoadingBlock label="Loading session…" />
      </main>
    );
  }

  if (!isStaff) {
    return (
      <main className="page-shell page-shell-narrow">
        <PageHeader eyebrow="Service floor" title="Kitchen board" back={{ href: "/", label: "Dhaba Express" }} />
        <div className="panel">
          <EmptyState icon="dish" title="Kitchen staff sign in required">
            <p>
              {user
                ? "You are signed in with a different account. Sign out from the header, then sign in with a kitchen staff account."
                : "Sign in with a kitchen staff account to see the live queue and update orders as you cook."}
            </p>
            {!user && <Link className="btn btn-primary" href="/login?next=/kitchen">Staff sign in</Link>}
          </EmptyState>
        </div>
      </main>
    );
  }

  const firstEligible = data?.waiting.find((order) => !order.preparation_block_reason)?.id;
  const stovePercent = data && data.status.max_simultaneous_preparing > 0
    ? Math.min(100, Math.round((data.status.orders_preparing / data.status.max_simultaneous_preparing) * 100))
    : 0;

  return (
    <main className="page-shell">
      <PageHeader
        eyebrow="Service floor"
        title="Kitchen board"
        subtitle="Orders move from waiting → preparing → cooked → ready. Tap the action as soon as each step is done."
        back={{ href: "/", label: "Dhaba Express" }}
        actions={
          <>
            {user.can_verify_cash && <Link className="btn btn-secondary btn-sm" href="/kitchen/cash"><AppIcon name="cash" />Cash desk</Link>}
            <button type="button" className="btn btn-secondary btn-sm" disabled={refreshing} onClick={() => void refresh()}>
              {refreshing ? <><span className="spinner" aria-hidden="true" /> Refreshing…</> : "↻ Refresh now"}
            </button>
          </>
        }
      />

      {error && (
        <div className="mb-4 grid justify-items-start gap-2">
          <Alert>{error}</Alert>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => void refresh()}>Try again</button>
        </div>
      )}

      {!data && !error && <LoadingBlock label="Loading kitchen queue…" />}

      {data && (
        <>
          <section className="panel mb-5" aria-label="Kitchen capacity">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="panel-title mb-1">Stove capacity</h2>
                <p className="m-0 text-sm text-muted">
                  {data.status.orders_preparing} of {data.status.max_simultaneous_preparing} stoves in use · {data.status.slots_available} free {data.status.slots_available === 1 ? "slot" : "slots"}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <StatusBadge tone={data.status.slots_available > 0 ? "green" : "red"}>
                  {data.status.slots_available > 0 ? `${data.status.slots_available} free` : "Kitchen full"}
                </StatusBadge>
                <StatusBadge tone={data.status.orders_waiting > 0 ? "amber" : "neutral"}>
                  {data.status.orders_waiting} waiting
                </StatusBadge>
              </div>
            </div>
            <div className="stove-meter mt-3">
              <div
                className="stove-track"
                role="progressbar"
                aria-label="Stoves in use"
                aria-valuemin={0}
                aria-valuemax={data.status.max_simultaneous_preparing}
                aria-valuenow={data.status.orders_preparing}
              >
                <div className="stove-fill" style={{ width: `${stovePercent}%` }} />
              </div>
              <p className="field-hint">
                Auto-refreshes every 10 seconds · last checked {new Date(data.checkedAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
              </p>
            </div>
          </section>

          <div className="grid gap-5 md:grid-cols-2 md:items-start">
            <section aria-labelledby="active-heading">
              <h2 id="active-heading" className="mb-3 flex flex-wrap items-center gap-2 text-lg font-extrabold tracking-tight">
                On the stove <StatusBadge tone="blue">{data.active.length}</StatusBadge>
              </h2>
              {data.active.length === 0 ? (
                <div className="panel panel-quiet">
                  <p className="m-0 text-sm text-muted">No orders on the stove right now. Start the next order from the waiting queue.</p>
                </div>
              ) : (
                <ul className="kitchen-col">
                  {data.active.map((order) => (
                    <KitchenCard
                      key={order.id}
                      order={order}
                      checkedAt={data.checkedAt}
                      busy={busyId === order.id}
                      onAdvance={() => void advance(order)}
                    />
                  ))}
                </ul>
              )}
            </section>

            <section aria-labelledby="waiting-heading">
              <h2 id="waiting-heading" className="mb-3 flex flex-wrap items-center gap-2 text-lg font-extrabold tracking-tight">
                Waiting queue <StatusBadge tone={data.waiting.length > 0 ? "amber" : "neutral"}>{data.waiting.length}</StatusBadge>
              </h2>
              {data.waiting.length === 0 ? (
                <div className="panel panel-quiet">
                  <p className="m-0 text-sm text-muted">No orders waiting. New orders will appear here automatically.</p>
                </div>
              ) : (
                <ul className="kitchen-col">
                  {data.waiting.map((order, index) => {
                    const blocked = Boolean(order.preparation_block_reason);
                    const noSlots = data.status.slots_available <= 0;
                    const hint = blocked
                      ? ""
                      : noSlots
                        ? "All stoves are busy — a slot opens when an active order is marked cooked or ready."
                        : order.id !== firstEligible
                          ? "Start the first eligible order in the queue before this one."
                          : "";
                    return (
                      <KitchenCard
                        key={order.id}
                        order={order}
                        position={index + 1}
                        busy={busyId === order.id}
                        disabled={blocked || (order.id !== firstEligible) || noSlots}
                        hint={hint}
                        onAdvance={() => void advance(order)}
                      />
                    );
                  })}
                </ul>
              )}
            </section>
          </div>
        </>
      )}
    </main>
  );
}

function KitchenCard({
  order,
  position,
  checkedAt = 0,
  busy,
  disabled = false,
  hint = "",
  onAdvance,
}: {
  order: KitchenOrder;
  position?: number;
  checkedAt?: number;
  busy: boolean;
  disabled?: boolean;
  hint?: string;
  onAdvance: () => void;
}) {
  const isWaiting = order.status === "waiting";
  const elapsed = order.status === "preparing"
    && checkedAt >= Date.parse(order.updated_at) + order.estimated_preparation_seconds * 1000;
  const cookingMinutes = Math.max(1, Math.ceil(order.estimated_preparation_seconds / 60));
  const label = isWaiting ? "Start preparation" : order.status === "preparing" ? "Mark cooked" : "Mark ready";

  return (
    <li className="kitchen-card" data-status={order.status}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="m-0 text-base font-extrabold tracking-tight">Order #{order.id.slice(0, 8)}</p>
          <p className="m-0 mt-0.5 text-xs text-muted" title={formatDateTime(order.created_at)}>
            Placed {timeAgo(order.created_at)}
          </p>
        </div>
        <StatusBadge tone={orderStatusTone(order.status)}>
          {isWaiting && position ? `Queue #${position}` : statusLabel(order.status)}
        </StatusBadge>
      </div>

      <ul className="kitchen-items">
        {order.order_items.map((line) => (
          <li key={line.id}>
            <span className="kitchen-qty">{line.quantity}×</span>
            <span>
              <strong>{line.food_name}</strong>{" "}
              <span className="mini-tag">{portionLabel(line.portion_size)} portion</span>
              {line.customization_names?.length ? (
                <span className="mt-0.5 block text-xs text-muted">{line.customization_names.join(" · ")}</span>
              ) : line.customization_ids.length > 0 ? (
                <span className="mt-0.5 block text-xs text-muted">{line.customization_ids.length} customization{line.customization_ids.length === 1 ? "" : "s"}</span>
              ) : null}
            </span>
          </li>
        ))}
      </ul>

      {order.preparation_block_reason && isWaiting && <Notice tone="amber">{order.preparation_block_reason}</Notice>}
      {elapsed && <Notice tone="amber">Cooking estimate elapsed — check the order before marking it cooked.</Notice>}
      {order.status !== "cooked" && (
        <p className="m-0 text-xs text-muted">Estimated cooking time ~{cookingMinutes} min</p>
      )}
      {hint && <p className="m-0 text-xs text-muted">{hint}</p>}

      <button
        type="button"
        className={`btn btn-sm w-full ${isWaiting ? "btn-primary" : "btn-amber"}`}
        disabled={busy || disabled}
        onClick={onAdvance}
      >
        {busy ? <><span className="spinner" aria-hidden="true" /> Updating…</> : label}
      </button>
    </li>
  );
}
