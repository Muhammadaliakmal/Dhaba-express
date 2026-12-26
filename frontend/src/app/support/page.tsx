"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { api, messageOf, type Ticket } from "@/lib/api";
import { useUser } from "@/lib/shop";

export default function SupportPage() {
  const user = useUser();
  const [tickets, setTickets] = useState<Ticket[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user?.role !== "admin" && user?.role !== "customer") return;
    let active = true;
    api.getSupportTickets().then((data) => { if (active) setTickets(data); })
      .catch((err: unknown) => { if (active) setError(messageOf(err, "Could not load support tickets.")); });
    return () => { active = false; };
  }, [user?.id, user?.role]);

  async function submit(event: FormEvent<HTMLFormElement>, ticketId?: string) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    setError("");
    try {
      const ticket = ticketId
        ? await api.replyToTicket(ticketId, String(data.get("reply")), String(data.get("status")))
        : await api.createSupportTicket({ subject: String(data.get("subject")), message: String(data.get("message")) });
      setTickets((previous) => ticketId ? previous?.map((item) => item.id === ticketId ? ticket : item) ?? [ticket]
        : [ticket, ...(previous ?? [])]);
      form.reset();
    } catch (err: unknown) {
      setError(messageOf(err, "Could not save the ticket."));
    } finally {
      setBusy(false);
    }
  }

  if (user === undefined) return <p className="p-5">Loading session…</p>;
  if (!user || user.role === "kitchen_staff") return <p className="p-5"><Link href="/login">Sign in to use support</Link></p>;

  return (
    <main className="mx-auto max-w-3xl p-5 text-zinc-900">
      <Link href={user.role === "admin" ? "/admin" : "/"} className="text-blue-700">Back to {user.role === "admin" ? "admin" : "menu"}</Link>
      <h1 className="my-4 text-3xl font-bold">Support tickets</h1>
      {error && <p role="alert" className="mb-3 text-red-700">{error}</p>}
      {user.role === "customer" && <form onSubmit={(event) => submit(event)} className="mb-5 grid gap-3 rounded border bg-white p-4">
        <label className="grid gap-1">Subject<input name="subject" required maxLength={100} className="rounded border p-2" /></label>
        <label className="grid gap-1">Message<textarea name="message" required maxLength={5000} className="rounded border p-2" /></label>
        <button disabled={busy} className="justify-self-start rounded bg-blue-600 px-3 py-2 text-white">Submit ticket</button>
      </form>}
      {!tickets && !error && <p role="status">Loading tickets…</p>}
      {tickets?.length === 0 && <p>No support tickets.</p>}
      <ul className="space-y-3">
        {tickets?.map((ticket) => <li key={ticket.id} className="space-y-2 rounded border bg-white p-4">
          <h2 className="font-semibold">{ticket.subject}</h2>
          <p className="text-sm capitalize text-zinc-600">{ticket.status.replaceAll("_", " ")}</p>
          <p className="whitespace-pre-wrap break-words">{ticket.message}</p>
          {ticket.admin_reply && <p className="whitespace-pre-wrap break-words">Staff reply · {ticket.admin_reply}</p>}
          {user.role === "admin" && <form onSubmit={(event) => submit(event, ticket.id)} className="grid gap-2">
            <label className="grid gap-1">Reply<textarea name="reply" required maxLength={5000} className="rounded border p-2" /></label>
            <label>Status <select name="status" defaultValue={ticket.status} className="rounded border p-1">
              <option value="open">Open</option><option value="in_progress">In progress</option>
              <option value="resolved">Resolved</option><option value="closed">Closed</option>
            </select></label>
            <button disabled={busy} className="justify-self-start text-blue-700">Save reply</button>
          </form>}
        </li>)}
      </ul>
    </main>
  );
}
