"use client";

import Link from "next/link";
import { useState } from "react";
import { useUser } from "@/lib/shop";
import { AppIcon, EmptyState, LoadingBlock, PageHeader, type IconName } from "@/components/ui";
import { InventoryPanel, MenuPanel } from "./catalog";
import {
  AuditPanel, BackupPanel, BroadcastPanel, CustomersPanel, DeliveryPanel,
  ReportsPanel, ReviewPanel, StaffPanel,
} from "./operations";

const panels = [
  ["Menu", MenuPanel, "dish"],
  ["Inventory and recipes", InventoryPanel, "grid"],
  ["Staff", StaffPanel, "profile"],
  ["Customers", CustomersPanel, "chat"],
  ["Delivery", DeliveryPanel, "receipt"],
  ["Reviews", ReviewPanel, "star"],
  ["Reports", ReportsPanel, "receipt"],
  ["Notifications", BroadcastPanel, "bell"],
  ["Audit history", AuditPanel, "check"],
  ["Backups", BackupPanel, "settings"],
] as const;

export default function AdminManagePage() {
  const user = useUser();
  const [active, setActive] = useState(0);
  const Panel = panels[active][1];

  if (user === undefined) {
    return (
      <main className="page-shell page-shell-wide">
        <PageHeader eyebrow="Administration" title="Restaurant management" back={{ href: "/admin", label: "Admin dashboard" }} />
        <LoadingBlock label="Loading session…" />
      </main>
    );
  }

  if (user?.role !== "admin") {
    return (
      <main className="page-shell page-shell-narrow">
        <PageHeader eyebrow="Administration" title="Restaurant management" back={{ href: "/login", label: "Sign in" }} />
        <div className="panel">
          <EmptyState icon="dish" title="Administrator sign in required">
            <p>
              {user
                ? "You are signed in with a different account. Sign out from the header, then sign in with an administrator account."
                : "Sign in with an administrator account to manage the menu, stock, staff, and reports."}
            </p>
            {!user ? (
              <Link className="btn btn-primary" href="/login?next=/admin/manage">Administrator sign in</Link>
            ) : (
              <Link className="btn btn-secondary" href={user.role === "kitchen_staff" ? "/kitchen" : "/"}>Go back</Link>
            )}
          </EmptyState>
        </div>
      </main>
    );
  }

  return (
    <main className="page-shell page-shell-wide">
      <PageHeader
        eyebrow="Administration"
        title="Restaurant management"
        subtitle="Everything behind the counter — menu, stock, staff, delivery, reports, and settings."
        back={{ href: "/admin", label: "Admin dashboard" }}
      />
      <div className="management-layout">
      <nav className="management-nav" aria-label="Management sections">
        {panels.map(([label, , icon], index) => (
          <button
            className="management-nav-item"
            key={label}
            type="button"
            aria-pressed={active === index}
            onClick={() => setActive(index)}
          >
            <AppIcon name={icon as IconName} />
            <span>{label}</span>
          </button>
        ))}
      </nav>
      <section className="management-content" aria-live="polite"><Panel /></section>
      </div>
    </main>
  );
}
