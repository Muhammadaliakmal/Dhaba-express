"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, API_BASE_URL, messageOf, type TrackingStatus } from "@/lib/api";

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

    function connect() {
      const token = localStorage.getItem("access_token");
      if (stopped || !token) return;
      const url = new URL(`/ws/orders/${orderId}`, API_BASE_URL);
      url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
      socket = new WebSocket(url, ["dhaba-orders", token]);
      socket.onmessage = (message) => {
        const update: { status: string; updated_at: string } = JSON.parse(message.data);
        setConnected(true);
        setOrder((previous) => previous && { ...previous, current_status: update.status, last_updated: update.updated_at });
      };
      socket.onclose = () => {
        if (stopped) return;
        setConnected(false);
        reconnect = setTimeout(connect, 3000);
      };
    }

    api.trackOrder(orderId).then((data) => {
      if (stopped) return;
      setOrder(data);
      connect();
    }).catch((err: unknown) => {
      if (!stopped) setError(messageOf(err, "Could not load this order."));
    });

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
        {order.estimated_delivery_minutes !== null && <p>Weather-based delivery estimate {order.estimated_delivery_minutes} minutes</p>}
        <p role="status" className="text-sm text-zinc-600">{connected ? "Live updates connected" : "Connecting to live updates…"}</p>
      </div>}
    </main>
  );
}
