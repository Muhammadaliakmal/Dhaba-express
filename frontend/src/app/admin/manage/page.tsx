"use client";

import Link from "next/link";
import { useState } from "react";
import { useUser } from "@/lib/shop";
import { InventoryPanel, MenuPanel } from "./catalog";
import { AuditPanel, BackupPanel, BroadcastPanel, CustomersPanel, DeliveryPanel, ReportsPanel, ReviewPanel, StaffPanel } from "./operations";

const panels = [
  ["Menu", MenuPanel], ["Inventory and recipes", InventoryPanel], ["Staff", StaffPanel],
  ["Customers", CustomersPanel], ["Delivery", DeliveryPanel], ["Reviews", ReviewPanel],
  ["Reports", ReportsPanel], ["Notifications", BroadcastPanel], ["Audit history", AuditPanel], ["Backups", BackupPanel],
] as const;

export default function AdminManagePage() {
  const user = useUser();
  const [active, setActive] = useState(0);
  const Panel = panels[active][1];

  if (user === undefined) return <p className="p-5">Loading session…</p>;
  if (user?.role !== "admin") return <p className="p-5"><Link href="/login">Administrator sign in required</Link></p>;

  return <main className="mx-auto max-w-6xl space-y-4 p-5 text-zinc-900">
    <Link href="/admin" className="text-blue-700">Admin dashboard</Link>
    <h1 className="text-3xl font-bold">Restaurant management</h1>
    <nav className="flex flex-wrap gap-2" aria-label="Management sections">
      {panels.map(([label], index) => <button className={`rounded-md border px-3 py-2 text-sm ${active === index ? "bg-blue-700 text-white" : "bg-white"}`}
        key={label} type="button" aria-pressed={active === index} onClick={() => setActive(index)}>{label}</button>)}
    </nav>
    <Panel />
  </main>;
}
