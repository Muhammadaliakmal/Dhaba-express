"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { signOut, useCart, useUser } from "@/lib/shop";

type NavItem = { href: string; label: string };

export function SiteHeader() {
  const pathname = usePathname();
  const user = useUser();
  const cart = useCart();
  const [open, setOpen] = useState(false);
  const count = cart?.reduce((total, item) => total + item.quantity, 0) ?? 0;

  const items: NavItem[] = user?.role === "admin"
    ? [
        { href: "/admin", label: "Dashboard" },
        { href: "/admin/orders", label: "Orders" },
        { href: "/admin/manage", label: "Restaurant management" },
        { href: "/support", label: "Support" },
        { href: "/reviews", label: "Reviews" },
        { href: "/notifications", label: "Inbox" },
      ]
    : user?.role === "kitchen_staff"
      ? [
          { href: "/kitchen", label: "Kitchen" },
          ...(user.can_verify_cash ? [{ href: "/kitchen/cash", label: "Cash desk" }] : []),
          { href: "/notifications", label: "Inbox" },
        ]
      : user?.role === "customer"
        ? [
            { href: "/", label: "Menu" },
            { href: "/orders", label: "My orders" },
            { href: "/support", label: "Support" },
            { href: "/reviews", label: "Reviews" },
            { href: "/notifications", label: "Inbox" },
            { href: "/profile", label: "Profile" },
          ]
        : [
            { href: "/", label: "Menu" },
            { href: "/reviews", label: "Reviews" },
            { href: "/login", label: "Sign in" },
          ];

  return (
    <>
    <a className="skip-link" href="#main-content">Skip to main content</a>
    <header className="site-header">
      <div className="site-header-inner">
        <Link className="site-brand" href="/" onClick={() => setOpen(false)} aria-label="Dhaba Express home">
          <span className="site-brand-mark" aria-hidden="true">D</span>
          <span>Dhaba <em>Express</em></span>
        </Link>
        <button
          type="button"
          className="site-menu-toggle"
          aria-label={open ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={open}
          aria-controls="primary-navigation"
          onClick={() => setOpen((value) => !value)}
        >
          <span aria-hidden="true" className={`site-menu-icon${open ? " site-menu-icon-open" : ""}`} />
        </button>
        <nav id="primary-navigation" aria-label="Primary navigation" className={`site-nav${open ? " site-nav-open" : ""}`}>
          {items.map((item) => {
            const current = item.href === "/" ? pathname === "/" : pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={current ? "page" : undefined}
                onClick={() => setOpen(false)}
              >
                {item.label}
              </Link>
            );
          })}
          {!user && <Link className="site-signup-link" href="/register" onClick={() => setOpen(false)}>Create account</Link>}
          {user && <button className="site-signout" type="button" onClick={() => { signOut(); setOpen(false); }}>Sign out</button>}
        </nav>
        {(!user || user.role === "customer") && (
          <Link className="site-cart-link" href="/cart" aria-label={`Shopping bag, ${count} ${count === 1 ? "item" : "items"}`}>
            <span aria-hidden="true">Bag</span><span className="site-cart-count">{count}</span>
          </Link>
        )}
      </div>
    </header>
    </>
  );
}
