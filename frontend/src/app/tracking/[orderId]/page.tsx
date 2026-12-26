"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, API_BASE_URL, isTemporaryApiFailure, messageOf, type TrackingStatus } from "@/lib/api";

export default function OrderTrackingPage() {
  return <Suspense fallback={<p className="p-5" role="status">Loading order…</p>}><OrderTracking /></Suspense>;
}

function OrderTracking() {
  const { orderId } = useParams<{ orderId: string }>();
  const [order, setOrder] = useState<TrackingStatus | null>(null);
  const [error, setError] = useState("");
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    let stopped = false;
    let socket: WebSocket | undefined;
    let reconnect: ReturnType<typeof setTimeout> | undefined;
    let failures = 0;

    function retry() {
      if (stopped) return;
      setConnected(false);
      const delay = Math.min(3000 * (2 ** Math.min(failures++, 4)), 30000);
      reconnect = setTimeout(readCurrent, delay);
    }

    function connect() {
      const token = localStorage.getItem("access_token");
      if (stopped) return;
      if (!token) {
        setError("Sign in again to receive live order updates.");
        return;
      }
      const url = new URL(`/ws/orders/${orderId}`, API_BASE_URL);
      url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
      socket = new WebSocket(url, ["dhaba-orders", token]);
      socket.onmessage = (message) => {
        let update: { status?: string; updated_at?: string; preparation_block_reason?: string | null; estimated_preparation_seconds?: number };
        try {
          update = JSON.parse(message.data);
        } catch {
          socket?.close(1000, "Unreadable update");
          return;
        }
        if (!update || typeof update.status !== "string" || typeof update.updated_at !== "string") return;
        const { status, updated_at } = update;
        failures = 0;
        setConnected(true);
        setOrder((previous) => previous && {
          ...previous,
          current_status: status,
          last_updated: updated_at,
          preparation_block_reason: update.preparation_block_reason ?? null,
          estimated_preparation_seconds: update.estimated_preparation_seconds ?? previous.estimated_preparation_seconds,
        });
      };
      socket.onclose = retry;
    }

    function readCurrent() {
      api.trackOrder(orderId).then((data) => {
        if (stopped) return;
        setOrder(data);
        setError("");
        connect();
      }).catch((err: unknown) => {
        if (stopped) return;
        setError(messageOf(err, "Could not load this order."));
        if (isTemporaryApiFailure(err)) retry();
        else setOrder(null);
      });
    }

    readCurrent();

    return () => { stopped = true; clearTimeout(reconnect); socket?.close(); };
  }, [orderId]);

  return (
    <main className="mx-auto max-w-xl p-5 text-zinc-900">
      <Link href="/orders" className="text-blue-700">My orders</Link>
      <h1 className="my-4 text-3xl font-bold">Track order</h1>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {!order && !error && <p role="status">Loading order…</p>}
      {order && <div className="space-y-3 rounded-lg border bg-white p-5">
        <p className="font-semibold capitalize" aria-live="polite">{order.current_status.replaceAll("_", " ")}</p>
        <p className="text-sm text-zinc-600">Updated {new Date(order.last_updated).toLocaleString()}</p>
        {order.preparation_block_reason && <p>{order.preparation_block_reason}</p>}
        {["waiting", "preparing"].includes(order.current_status) && <p>Estimated cooking time {Math.ceil(order.estimated_preparation_seconds / 60)} minutes</p>}
        {order.estimated_delivery_minutes !== null && <p>Estimated delivery time (weather estimate): {order.estimated_delivery_minutes} minutes</p>}
        <p role="status" className="text-sm text-zinc-600">{connected ? "Live updates connected" : "Connecting to live updates…"}</p>
      </div>}
    </main>
  );
}
