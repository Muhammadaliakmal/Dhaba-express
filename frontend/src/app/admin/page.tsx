"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, messageOf, type DashboardStats } from "@/lib/api";
import { statusLabel } from "@/lib/format";
import { money } from "@/lib/shop";
import { Alert, AppIcon, PageHeader, Skeleton, type IconName } from "@/components/ui";

const SHORTCUTS: Array<{ href: string; icon: IconName; title: string; desc: string }> = [
  { href: "/admin/orders", icon: "receipt", title: "Manage orders", desc: "Update statuses and confirm cash" },
  { href: "/admin/manage", icon: "settings", title: "Restaurant management", desc: "Menu, inventory, staff, reports" },
  { href: "/admin/cash", icon: "cash", title: "Cash desk", desc: "Confirm and reconcile cash payments" },
  { href: "/admin/support", icon: "chat", title: "Support tickets", desc: "Reply to customer questions" },
  { href: "/notifications", icon: "bell", title: "Inbox", desc: "Low-stock and order alerts" },
  { href: "/", icon: "dish", title: "View storefront", desc: "See the menu as customers do" },
];

export default function AdminDashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    api.getDashboardStats().then((data) => {
      if (active) {
        setStats(data);
        setError("");
      }
    }).catch((err: unknown) => {
      if (active) setError(messageOf(err, "Could not load the dashboard."));
    });
    return () => { active = false; };
  }, [reloadKey]);

  function reload() {
    setError("");
    setStats(null);
    setReloadKey((key) => key + 1);
  }

  const statusEntries = stats ? Object.entries(stats.orders_by_status).sort((a, b) => b[1] - a[1]) : [];
  const maxStatusCount = Math.max(1, ...statusEntries.map(([, count]) => count));

  return (
    <main className="page-shell page-shell-wide">
      <PageHeader
        eyebrow="Administration"
        title="Dashboard"
        subtitle="A live snapshot of orders, revenue, and stock across Dhaba Express."
        back={{ href: "/", label: "View storefront" }}
        actions={
          <>
            <button type="button" className="btn btn-secondary btn-sm" onClick={reload}>↻ Refresh</button>
            <Link className="btn btn-primary btn-sm" href="/admin/orders">Manage orders</Link>
          </>
        }
      />

      {error && (
        <div className="mb-4 grid justify-items-start gap-2">
          <Alert>{error}</Alert>
          {!stats && <button type="button" className="btn btn-secondary btn-sm" onClick={reload}>Try again</button>}
        </div>
      )}

      {!stats && !error && (
        <>
          <p role="status" className="loading-row mb-4"><span className="spinner" aria-hidden="true" />Loading statistics…</p>
          <div className="stat-grid mb-5" aria-hidden="true">
            {[0, 1, 2, 3].map((index) => (
              <div className="stat-card" key={index}>
                <Skeleton className="h-3 w-24" />
                <Skeleton className="h-7 w-28" />
                <Skeleton className="h-3 w-32" />
              </div>
            ))}
          </div>
        </>
      )}

      {stats && (
        <dl className="stat-grid mb-5">
          <div className="stat-card">
            <dt className="stat-label"><AppIcon name="receipt" className="stat-icon" />Total orders</dt>
            <dd className="stat-value m-0">{stats.total_orders.toLocaleString()}</dd>
            <dd className="stat-hint m-0">All orders placed to date</dd>
          </div>
          <div className="stat-card">
            <dt className="stat-label"><AppIcon name="cash" className="stat-icon" />Revenue</dt>
            <dd className="stat-value m-0">{money(stats.total_revenue_cents)}</dd>
            <dd className="stat-hint m-0">Recorded across completed sales</dd>
          </div>
          <div className="stat-card">
            <dt className="stat-label"><AppIcon name="grid" className="stat-icon" />Average completed order</dt>
            <dd className="stat-value m-0">{money(stats.average_order_value_cents)}</dd>
            <dd className="stat-hint m-0">Average value per completed order</dd>
          </div>
          <div className="stat-card" data-tone={stats.low_stock_ingredients > 0 ? "red" : undefined}>
            <dt className="stat-label"><AppIcon name="warning" className="stat-icon" />Low-stock ingredients</dt>
            <dd className="stat-value m-0">{stats.low_stock_ingredients.toLocaleString()}</dd>
            <dd className="stat-hint m-0">{stats.low_stock_ingredients > 0 ? "At or below minimum — restock soon" : "All ingredients are stocked"}</dd>
          </div>
        </dl>
      )}

      <section className="mb-6" aria-labelledby="shortcuts-heading">
        <h2 id="shortcuts-heading" className="mb-3 text-lg font-extrabold tracking-tight">Jump to</h2>
        <div className="quick-grid">
          {SHORTCUTS.map((item) => (
            <Link className="quick-link" href={item.href} key={item.href}>
              <span className="quick-link-icon"><AppIcon name={item.icon} /></span>
              <span>
                <strong>{item.title}</strong>
                <span>{item.desc}</span>
              </span>
            </Link>
          ))}
        </div>
      </section>

      {stats && (
        <div className="grid gap-5">
          <section className="panel" aria-labelledby="status-heading">
            <h2 id="status-heading" className="panel-title">Orders by status</h2>
            {statusEntries.length === 0 ? (
              <p className="m-0 text-sm text-muted">No orders yet. New orders will show up here as soon as customers check out.</p>
            ) : (
              <ul className="status-bars">
                {statusEntries.map(([status, count]) => (
                  <li className="status-bar-row" key={status}>
                    <span>{statusLabel(status)}</span>
                    <span className="status-bar-track" aria-hidden="true">
                      <span className="status-bar-fill" style={{ width: `${Math.round((count / maxStatusCount) * 100)}%` }} />
                    </span>
                    <span className="status-bar-count">{count}</span>
                  </li>
                ))}
              </ul>
            )}
            <p className="field-hint mt-4">
              Need to move an order along? Open <Link className="link" href="/admin/orders">Manage orders</Link>.
            </p>
          </section>

        </div>
      )}
    </main>
  );
}
