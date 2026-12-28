"use client";

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { api, messageOf, type KitchenBoard, type KitchenOrder } from "@/lib/api";
import { formatDateTime, orderStatusTone, portionLabel, statusLabel } from "@/lib/format";
import { Alert, LoadingBlock, Notice, PageHeader, StatusBadge } from "@/components/ui";

const REFRESH_MS = 2000;

export default function KitchenDashboardPage() {
  const [board, setBoard] = useState<KitchenBoard | null>(null);
  const [clock, setClock] = useState(0);
  const [connectionError, setConnectionError] = useState("");
  const [actionError, setActionError] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [busyId, setBusyId] = useState("");
  const request = useRef<AbortController | null>(null);
  const runningAction = useRef(false);
  const clockOffset = useRef(0);

  const refresh = useCallback(async () => {
    if (request.current || runningAction.current || !navigator.onLine) return;
    const controller = new AbortController();
    request.current = controller;
    setRefreshing(true);
    const timeout = window.setTimeout(() => controller.abort(), 10000);
    try {
      const data = await api.kitchenBoard(controller.signal);
      if (request.current !== controller) return;
      clockOffset.current = Date.parse(data.checked_at) - Date.now();
      setClock(Date.now() + clockOffset.current);
      setBoard(data);
      setConnectionError("");
    } catch (err: unknown) {
      if (request.current === controller) {
        setConnectionError(controller.signal.aborted ? "The kitchen update timed out." : messageOf(err, "Could not reach the kitchen queue."));
      }
    } finally {
      clearTimeout(timeout);
      if (request.current === controller) {
        request.current = null;
        setRefreshing(false);
      }
    }
  }, []);

  useEffect(() => {
    const reconnect = () => void refresh();
    const refreshVisibleBoard = () => {
      if (document.visibilityState === "visible") reconnect();
    };
    const offline = () => {
      const activeRequest = request.current;
      request.current = null;
      activeRequest?.abort();
      setRefreshing(false);
      setConnectionError("Connection lost. The board will sync when you reconnect.");
    };
    const initial = window.setTimeout(() => navigator.onLine ? reconnect() : offline(), 0);
    const refreshTimer = window.setInterval(refreshVisibleBoard, REFRESH_MS);
    const clockTimer = window.setInterval(() => setClock(Date.now() + clockOffset.current), 1000);
    document.addEventListener("visibilitychange", refreshVisibleBoard);
    window.addEventListener("online", reconnect);
    window.addEventListener("focus", reconnect);
    window.addEventListener("offline", offline);
    return () => {
      clearTimeout(initial);
      clearInterval(refreshTimer);
      clearInterval(clockTimer);
      const activeRequest = request.current;
      request.current = null;
      activeRequest?.abort();
      document.removeEventListener("visibilitychange", refreshVisibleBoard);
      window.removeEventListener("online", reconnect);
      window.removeEventListener("focus", reconnect);
      window.removeEventListener("offline", offline);
    };
  }, [refresh]);

  async function advance(order: KitchenOrder) {
    if (runningAction.current || connectionError) return;
    runningAction.current = true;
    const activeRequest = request.current;
    request.current = null;
    activeRequest?.abort();
    setBusyId(order.id);
    setActionError("");
    try {
      if (order.status === "waiting") await api.startPreparing(order.id);
      else await api.updateKitchenOrderStatus(order.id, order.status === "preparing" ? "cooked" : "ready");
    } catch (err: unknown) {
      setActionError(messageOf(err, "Could not update order."));
    } finally {
      runningAction.current = false;
      await refresh();
      setBusyId("");
    }
  }

  const firstEligible = board?.waiting.find((order) => !order.preparation_block_reason)?.id;
  const controlsLocked = Boolean(busyId || connectionError);

  return <main className="page-shell page-shell-wide">
    <PageHeader title="Kitchen board" actions={<button className="btn btn-secondary btn-sm" type="button"
      disabled={refreshing || !!busyId} onClick={() => void refresh()}>Refresh board</button>} />
    {connectionError && <div className="mb-4"><Alert>{connectionError} {board && "Showing the last synced board. Cooking actions resume after the next successful sync."}</Alert></div>}
    {actionError && <div className="mb-4"><Alert>{actionError}</Alert></div>}
    {!board && !connectionError && <LoadingBlock label="Loading kitchen queue…" />}
    {board && <>
      <section className="panel kitchen-summary" aria-label="Kitchen overview">
        <div><strong>{board.status.orders_preparing} / {board.status.max_simultaneous_preparing}</strong><span>Stoves in use</span></div>
        <div><strong>{board.status.orders_waiting}</strong><span>Waiting</span></div>
        <div><strong>{board.ready.length}</strong><span>Recent orders ready</span></div>
        <div><StatusBadge tone={connectionError ? "amber" : "green"}>{connectionError ? "Reconnecting" : "Live"}</StatusBadge>
          <span>Last synced {new Date(board.checked_at).toLocaleTimeString()}</span></div>
      </section>
      <div className="kitchen-lanes">
        <Lane title="Waiting queue" count={board.waiting.length} empty="New orders will appear here.">
          {board.waiting.map((order, index) => {
            let waitReason = order.preparation_block_reason;
            if (!waitReason && board.status.slots_available === 0) waitReason = "Waiting for a free stove.";
            if (!waitReason && order.id !== firstEligible) waitReason = "An earlier eligible order is ahead.";
            return <KitchenCard key={order.id} order={order} position={index + 1} now={clock}
              busy={busyId === order.id} disabled={controlsLocked || !!waitReason} waitReason={waitReason}
              onAdvance={() => void advance(order)} />;
          })}
        </Lane>
        <Lane title="Cooking and packing" count={board.active.length} empty="No orders are cooking or being packed.">
          {board.active.map((order) => <KitchenCard key={order.id} order={order} now={clock} busy={busyId === order.id}
            disabled={controlsLocked} onAdvance={() => void advance(order)} />)}
        </Lane>
        <Lane title="Ready for handoff" count={board.ready.length} empty="No ready orders are awaiting handoff.">
          {board.ready.map((order) => <KitchenCard key={order.id} order={order} now={clock} />)}
        </Lane>
      </div>
    </>}
  </main>;
}

function Lane({ title, count, empty, children }: { title: string; count: number; empty: string; children: ReactNode }) {
  return <section className="kitchen-lane" aria-label={title}>
    <h2>{title} <StatusBadge tone="neutral">{count}</StatusBadge></h2>
    {count ? <ul className="kitchen-col">{children}</ul> : <p className="panel panel-quiet text-sm text-muted">{empty}</p>}
  </section>;
}

function KitchenCard({ order, now, position, busy, disabled, waitReason, onAdvance }: {
  order: KitchenOrder; now: number; position?: number; busy?: boolean; disabled?: boolean;
  waitReason?: string | null; onAdvance?: () => void;
}) {
  const seconds = order.estimated_ready_at ? Math.ceil((Date.parse(order.estimated_ready_at) - now) / 1000) : null;
  const remaining = seconds === null ? "" : `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  const action = order.status === "waiting" ? "Start preparation" : order.status === "preparing" ? "Mark cooked" : "Mark ready";

  return <li className="kitchen-card" data-status={order.status}>
    <div className="flex flex-wrap items-start justify-between gap-2">
      <div><strong title={order.id}>Order #{order.id.slice(0, 8)}</strong><p className="row-meta">{formatDateTime(order.created_at)}</p></div>
      <StatusBadge tone={orderStatusTone(order.status)}>{position ? `Queue #${position}` : statusLabel(order.status)}</StatusBadge>
    </div>
    <ul className="kitchen-items">
      {order.order_items.map((line) => <li key={line.id}>
        <span className="kitchen-qty">{line.quantity}×</span>
        <span><strong>{line.food_name}</strong> <span className="mini-tag">{portionLabel(line.portion_size)}</span>
          {!!line.customization_names?.length && <span className="mt-1 block text-sm">{line.customization_names.join(" · ")}</span>}
          {!line.customization_names?.length && !!line.customization_ids.length && <span className="mt-1 block text-sm">{line.customization_ids.length} extras</span>}
        </span>
      </li>)}
    </ul>
    {waitReason && <Notice tone="amber">{waitReason}</Notice>}
    {seconds !== null && (seconds > 0
      ? <p className="kitchen-timer"><strong>{remaining}</strong> estimated remaining</p>
      : <Notice tone="amber">Estimate elapsed. Check the food before marking it cooked.</Notice>)}
    {position && <p className="field-hint">Estimated cooking time {Math.ceil(order.estimated_preparation_seconds / 60)} min</p>}
    {onAdvance && <button type="button" className={`btn w-full ${order.status === "waiting" ? "btn-primary" : "btn-amber"}`}
      disabled={disabled} onClick={onAdvance}>{busy ? "Updating…" : action}</button>}
  </li>;
}
