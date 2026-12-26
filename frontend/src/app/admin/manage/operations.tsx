"use client";

import { useState, type FormEvent } from "react";
import { api, messageOf, type SalesReport, type Zone } from "@/lib/api";
import { money } from "@/lib/shop";
import { boxClass, buttonClass, Feedback, Field, formValues, inputClass, usePanel } from "./panel";

const loadStaff = () => api.staff();
const loadCustomers = () => api.customers();
const loadZones = () => api.getDeliveryZones();
const loadReviews = () => api.moderation();
const loadAudit = () => api.auditEntries();
const loadBackups = () => api.backups();

export function StaffPanel() {
  const panel = usePanel(loadStaff);
  const { data, run, busy } = panel;

  function add(event: FormEvent<HTMLFormElement>) {
    const form = event.currentTarget;
    const values = formValues(event);
    void run(() => api.createStaff({
      username: String(values.get("username")).trim(), email: String(values.get("email")).trim(),
      password: String(values.get("password")), role: "kitchen_staff",
    }), "Staff account created.").then((ok) => { if (ok) form.reset(); });
  }

  return <section className={boxClass}>
    <h2 className="mb-3 text-lg font-semibold">Kitchen staff</h2>
    <Feedback {...panel} loading={!data} />
    <form className="my-3 grid items-end gap-2 sm:grid-cols-4" onSubmit={add}>
      <Field label="Username"><input className={inputClass} name="username" required minLength={3} maxLength={50} /></Field>
      <Field label="Email"><input className={inputClass} name="email" type="email" required maxLength={100} /></Field>
      <Field label="Initial password"><input className={inputClass} name="password" type="password" autoComplete="new-password" required minLength={8} maxLength={128} /></Field>
      <button className={buttonClass} disabled={busy}>Create account</button>
    </form>
    {data?.length === 0 && <p>No staff accounts.</p>}
    {data?.map((staff) => <div key={staff.id} className="flex flex-wrap items-center justify-between gap-3 border-t py-3">
      <div><p className="font-medium">{staff.username} {staff.is_active ? "" : "(inactive)"}</p><p className="text-sm">{staff.email}</p></div>
      {staff.is_active && <div className="flex flex-wrap items-center gap-4 text-sm">
        <label><input className="mr-2" type="checkbox" checked={staff.can_verify_cash} disabled={busy}
          onChange={(event) => { const allowed = event.target.checked; void run(() => api.cashPermission(staff.id, allowed)); }} />Can verify cash</label>
        <button className="text-red-700" disabled={busy} type="button" onClick={() => {
          if (window.confirm(`Deactivate ${staff.username}?`)) void run(() => api.deactivateStaff(staff.id), "Staff account deactivated.");
        }}>Deactivate</button>
      </div>}
    </div>)}
  </section>;
}

export function CustomersPanel() {
  const panel = usePanel(loadCustomers);
  return <section className={boxClass}>
    <h2 className="mb-3 text-lg font-semibold">Customer accounts</h2>
    <Feedback {...panel} loading={!panel.data} />
    {panel.data?.length === 0 && <p>No customer accounts.</p>}
    {panel.data?.map((user) => <div key={user.id} className="flex flex-wrap justify-between gap-3 border-t py-2 text-sm">
      <span className="font-medium">{user.username}</span><span>{user.email}</span><span>{user.is_active ? "Active" : "Inactive"}</span>
      <button type="button" className="text-blue-700" disabled={panel.busy} onClick={() => {
        const action = user.is_active ? "Deactivate" : "Reactivate";
        if (window.confirm(`${action} ${user.username}?`)) void panel.run(() => api.customerStatus(user.id, !user.is_active));
      }}>{user.is_active ? "Deactivate" : "Reactivate"}</button>
    </div>)}
  </section>;
}

export function DeliveryPanel() {
  const panel = usePanel(loadZones);
  const { data, busy, run } = panel;

  function save(event: FormEvent<HTMLFormElement>, id?: string) {
    const form = event.currentTarget;
    const values = formValues(event);
    void run(() => api.saveZone({
      name: String(values.get("name")).trim(), max_distance_km: Number(values.get("distance")),
      rate_per_km: Math.round(Number(values.get("rate")) * 100), min_fee_cents: Math.round(Number(values.get("minimum")) * 100),
      is_active: values.has("active"),
    }, id)).then((ok) => { if (ok && !id) form.reset(); });
  }

  return <section className={boxClass}>
    <h2 className="mb-3 text-lg font-semibold">Delivery zones</h2>
    <Feedback {...panel} loading={!data} />
    <form className="my-3 grid items-end gap-2 sm:grid-cols-3" onSubmit={save}>
      <ZoneFields /><button className={buttonClass} disabled={busy}>Add zone</button>
    </form>
    {data?.length === 0 && <p>No delivery zones. Pickup remains available.</p>}
    {data?.map((zone) => <details className="border-t py-2" key={zone.id}>
      <summary className="cursor-pointer">{zone.name} · {zone.max_distance_km} km{zone.is_active ? "" : " (inactive)"}</summary>
      <form key={JSON.stringify(zone)} className="mt-2 grid items-end gap-2 sm:grid-cols-3" onSubmit={(event) => save(event, zone.id)}>
        <ZoneFields zone={zone} /><button className={buttonClass} disabled={busy}>Save zone</button>
      </form>
    </details>)}
  </section>;
}

function ZoneFields({ zone }: { zone?: Zone }) {
  return <>
    <Field label="Zone name"><input className={inputClass} name="name" required maxLength={50} defaultValue={zone?.name} /></Field>
    <Field label="Maximum distance (km)"><input className={inputClass} name="distance" type="number" min="0.01" step="0.01" required defaultValue={zone?.max_distance_km} /></Field>
    <Field label="Rate per km (PKR)"><input className={inputClass} name="rate" type="number" min="0.01" step="0.01" required defaultValue={zone ? zone.rate_per_km / 100 : undefined} /></Field>
    <Field label="Minimum fee (PKR)"><input className={inputClass} name="minimum" type="number" min="0" step="0.01" required defaultValue={zone ? zone.min_fee_cents / 100 : 0} /></Field>
    <label className="text-sm"><input className="mr-2" type="checkbox" name="active" defaultChecked={zone?.is_active ?? true} />Active</label>
  </>;
}

export function ReviewPanel() {
  const panel = usePanel(loadReviews);
  return <section className={boxClass}>
    <h2 className="mb-3 text-lg font-semibold">Review moderation</h2>
    <Feedback {...panel} loading={!panel.data} />
    {panel.data?.length === 0 && <p>No reviews to moderate.</p>}
    {panel.data?.map((review) => <div key={review.id} className="space-y-2 border-t py-3">
      <p className="text-sm font-semibold">Order {review.order_id.slice(0, 8)} · {review.rating}/5 · {review.status}</p>
      <p className="whitespace-pre-wrap break-words text-sm">{review.comment}</p>
      {review.status !== "removed" && <div className="flex gap-3 text-sm">
        <button type="button" className="text-blue-700" disabled={panel.busy} onClick={() =>
          panel.run(() => api.moderateReview(review.id, review.status === "visible" ? "hidden" : "visible"))}>
          {review.status === "visible" ? "Hide review" : "Show review"}
        </button>
        <button type="button" className="text-red-700" disabled={panel.busy} onClick={() => {
          if (window.confirm("Remove this review from display? Its audit record will be kept.")) {
            void panel.run(() => api.moderateReview(review.id, "removed"));
          }
        }}>Remove review</button>
      </div>}
    </div>)}
  </section>;
}

export function ReportsPanel() {
  const [report, setReport] = useState<SalesReport | null>(null);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(format: "json" | "pdf" | "excel") {
    setBusy(true);
    setError("");
    try {
      if (format === "json") setReport(await api.generateReport(dateFrom, dateTo));
      else {
        const file = await api.downloadReport(format, dateFrom, dateTo);
        const href = URL.createObjectURL(file);
        const link = document.createElement("a");
        link.href = href;
        link.download = format === "pdf" ? "sales-report.pdf" : "sales-report.xlsx";
        link.click();
        setTimeout(() => URL.revokeObjectURL(href), 1000);
      }
    } catch (err: unknown) {
      setError(messageOf(err, "Report could not be generated."));
    } finally {
      setBusy(false);
    }
  }

  return <section className={boxClass}>
    <h2 className="mb-3 text-lg font-semibold">Sales reports</h2>
    <form className="my-3 flex flex-wrap items-end gap-3" onSubmit={(event) => { event.preventDefault(); void run("json"); }}>
      <Field label="From"><input type="date" className={inputClass} value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} /></Field>
      <Field label="Through"><input type="date" className={inputClass} value={dateTo} min={dateFrom || undefined} onChange={(event) => setDateTo(event.target.value)} /></Field>
      <button className={buttonClass} disabled={busy}>View report</button>
      <button type="button" disabled={busy} className="text-blue-700" onClick={() => run("pdf")}>Download PDF</button>
      <button type="button" disabled={busy} className="text-blue-700" onClick={() => run("excel")}>Download Excel</button>
    </form>
    <Feedback error={error} feedback="" loading={busy} />
    {report && <div className="space-y-3">
      <p>Completed orders {report.total_orders} · Revenue {money(report.total_revenue_cents)}</p>
      {report.sales_trend.length === 0 && <p>No completed orders in this date range.</p>}
      <ReportGroup title="Sales by day" rows={report.sales_trend.map((row) => [row.date, `${row.orders} orders`, money(row.revenue_cents)])} />
      <ReportGroup title="Best sellers" rows={report.best_selling_items.map((row) => [row.food_id, String(row.count)])} />
      <ReportGroup title="Inventory" rows={report.inventory_status.map((row) => [row.name, `${row.current_stock} ${row.unit}`, row.is_low_stock ? "Low stock" : "In stock"])} />
      <ReportGroup title="Ingredient consumption" rows={report.ingredient_consumption.map((row) => [
        report.inventory_status.find((item) => item.id === row.ingredient_id)?.name ?? row.ingredient_id, String(row.quantity),
      ])} />
      <ReportGroup title="Cash payments" rows={report.payment_reports.map((row) => [row.method, row.status, String(row.count), money(row.total_cents)])} />
    </div>}
  </section>;
}

function ReportGroup({ title, rows }: { title: string; rows: string[][] }) {
  return <div>
    <h3 className="font-medium">{title}</h3>
    {rows.length === 0 ? <p className="text-sm text-zinc-600">No records.</p> :
      <ul className="list-disc pl-5 text-sm">{rows.map((row, index) => <li key={index} className="break-words">{row.join(" · ")}</li>)}</ul>}
  </div>;
}

export function BroadcastPanel() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  async function send(event: FormEvent<HTMLFormElement>) {
    const form = event.currentTarget;
    const data = formValues(event);
    setBusy(true);
    setError("");
    setFeedback("");
    try {
      const enteredIds = String(data.get("recipients")).split(/[\s,]+/).filter(Boolean);
      if (enteredIds.length === 0 && !window.confirm("Send this notification to all active customers?")) return;
      const result = await api.sendNotification(String(data.get("title")), String(data.get("message")), enteredIds.length ? enteredIds : undefined);
      setFeedback(`Notification sent to ${result.recipient_count} customers.`);
      form.reset();
    } catch (err: unknown) {
      setError(messageOf(err, "Notification could not be sent."));
    } finally {
      setBusy(false);
    }
  }

  return <section className={boxClass}>
    <h2 className="mb-3 text-lg font-semibold">Send in-app notification</h2>
    <Feedback error={error} feedback={feedback} />
    <form onSubmit={send} className="grid gap-3">
      <Field label="Title"><input className={inputClass} name="title" required maxLength={120} /></Field>
      <Field label="Message"><textarea className={inputClass} name="message" required maxLength={2000} /></Field>
      <Field label="Customer IDs (leave blank for all active customers)"><input className={inputClass} name="recipients" /></Field>
      <button className={buttonClass} disabled={busy}>Send notification</button>
    </form>
  </section>;
}

export function AuditPanel() {
  const panel = usePanel(loadAudit);
  return <section className={boxClass}>
    <h2 className="mb-3 text-lg font-semibold">Audit history</h2>
    <Feedback {...panel} loading={!panel.data} />
    {panel.data?.length === 0 && <p>No audit entries.</p>}
    {panel.data?.map((entry) => <div key={entry.id} className="space-y-1 border-t py-2 text-sm">
      <p className="font-semibold">{entry.action.replaceAll("_", " ")} · {new Date(entry.created_at).toLocaleString()}</p>
      <p className="break-words">Actor {entry.user_id}</p>
      <p className="break-words">{entry.target_table} · {entry.target_id}</p>
      {entry.details && <pre className="whitespace-pre-wrap break-words">{JSON.stringify(entry.details, null, 2)}</pre>}
    </div>)}
  </section>;
}

export function BackupPanel() {
  const panel = usePanel(loadBackups);
  const [restored, setRestored] = useState("");
  return <section className={boxClass}>
    <h2 className="mb-3 text-lg font-semibold">Database backups</h2>
    <Feedback {...panel} loading={!panel.data} />
    {restored && <p role="status">Verified record counts in {restored}.</p>}
    <button type="button" className={buttonClass} disabled={panel.busy || !panel.data} onClick={() => panel.run(api.createBackup.bind(api), "Backup created.")}>
      Create backup
    </button>
    {panel.data?.length === 0 && <p className="mt-2">No backups recorded.</p>}
    {panel.data?.map((backup) => <form key={backup.id} className="mt-3 space-y-2 border-t pt-2" onSubmit={(event) => {
      const values = formValues(event);
      const name = String(values.get("destination")).trim();
      void panel.run(async () => {
        const result = await api.restoreBackup(backup.id, name);
        setRestored(result.database);
      }, "Restore complete.");
    }}>
      <p className="text-sm">{new Date(backup.created_at).toLocaleString()} · {backup.size_bytes.toLocaleString()} bytes</p>
      <Field label="Confirm the configured empty restore database name"><input className={inputClass} name="destination" required maxLength={63}
        pattern="[a-zA-Z0-9_]+_restore_test" /></Field>
      <button className={buttonClass} disabled={panel.busy}>Restore to test database</button>
    </form>)}
  </section>;
}
