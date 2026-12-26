"use client";

import Link from "next/link";
import { useState } from "react";
import { useUser } from "@/lib/shop";
import { EmptyState, LoadingBlock, PageHeader } from "@/components/ui";
import { InventoryPanel, MenuPanel } from "./catalog";
import {
  AuditPanel, BackupPanel, BroadcastPanel, CustomersPanel, DeliveryPanel,
  ReportsPanel, ReviewPanel, StaffPanel,
} from "./operations";

const panels = [
  ["Menu", MenuPanel],
  ["Inventory and recipes", InventoryPanel],
  ["Staff", StaffPanel],
  ["Customers", CustomersPanel],
  ["Delivery", DeliveryPanel],
  ["Reviews", ReviewPanel],
  ["Reports", ReportsPanel],
  ["Notifications", BroadcastPanel],
  ["Audit history", AuditPanel],
  ["Backups", BackupPanel],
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
          <EmptyState icon="🔐" title="Administrator sign in required">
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
      <nav className="chip-row mb-5" aria-label="Management sections">
        {panels.map(([label], index) => (
          <button
            className="chip"
            key={label}
            type="button"
            aria-pressed={active === index}
            onClick={() => setActive(index)}
          >
            {label}
          </button>
        ))}
      </nav>
      <Panel />
    </main>
  );
}
