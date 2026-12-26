"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, messageOf, type Notification } from "@/lib/api";
import { useUser } from "@/lib/shop";

export default function NotificationsPage() {
  const user = useUser();
  const [items, setItems] = useState<Notification[] | null>(null);
  const [error, setError] = useState("");
  const [unread, setUnread] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!user?.id) return;
    let active = true;
    api.notifications(0, unread).then((result) => { if (active) setItems(result); })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load notifications.")); });
    return () => { active = false; };
  }, [user?.id, unread]);

  async function read(id: string) {
    setBusy(true);
    setError("");
    try {
      const changed = await api.readNotification(id);
      setItems((previous) => unread ? (previous ?? []).filter((item) => item.id !== id)
        : (previous ?? []).map((item) => item.id === id ? changed : item));
    } catch (err: unknown) {
      setError(messageOf(err, "Could not mark notification read."));
    } finally {
      setBusy(false);
    }
  }

  if (user === undefined) return <p className="p-5">Loading session…</p>;
  if (!user) return <p className="p-5"><Link href="/login">Sign in to view notifications</Link></p>;
  return <main className="mx-auto max-w-3xl space-y-4 p-5">
    <Link href="/" className="text-blue-700">Dhaba Express</Link>
    <h1 className="text-3xl font-bold">Notifications</h1>
    <label className="text-sm"><input className="mr-2" type="checkbox" checked={unread} disabled={busy} onChange={(event) => {
      setItems(null);
      setError("");
      setUnread(event.target.checked);
    }} />Unread only</label>
    {error && <p role="alert" className="text-red-700">{error}</p>}
    {!items && !error && <p role="status">Loading notifications…</p>}
    {items?.length === 0 && <p>No {unread ? "unread " : ""}notifications.</p>}
    <ul className="space-y-2">{items?.map((item) => <li key={item.id} className="space-y-2 rounded border bg-white p-4">
      <h2 className="font-semibold">{item.title} {!item.read_at && <span className="ml-2 text-sm text-blue-800">Unread</span>}</h2>
      <p className="whitespace-pre-wrap break-words">{item.message}</p>
      <p className="text-sm text-zinc-600">{new Date(item.created_at).toLocaleString()}</p>
      {item.order_id && user.role === "customer" && <Link className="mr-4 text-sm text-blue-700" href={`/tracking/${item.order_id}`}>Track order</Link>}
      {!item.read_at && <button className="text-sm text-blue-700" type="button" onClick={() => read(item.id)} disabled={busy}>Mark read</button>}
    </li>)}</ul>
  </main>;
}
