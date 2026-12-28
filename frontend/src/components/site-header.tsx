"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { initials, roleLabel } from "@/lib/format";
import { AppIcon, type IconName } from "@/components/ui";
import { signOut, useCart, useUser } from "@/lib/shop";
import { roleHome } from "@/lib/workspaces";

type NavItem = { href: string; label: string; icon: IconName };

export function SiteHeader() {
  const pathname = usePathname();
  const router = useRouter();
  const user = useUser();
  const cart = useCart();
  const [open, setOpen] = useState(false);
  const menuToggle = useRef<HTMLButtonElement>(null);
  const count = cart?.reduce((total, item) => total + item.quantity, 0) ?? 0;

  const items: NavItem[] = user?.role === "admin"
    ? [
        { href: "/admin", label: "Dashboard", icon: "grid" },
        { href: "/admin/orders", label: "Orders", icon: "receipt" },
        { href: "/admin/manage", label: "Management", icon: "settings" },
        { href: "/admin/support", label: "Support", icon: "chat" },
        { href: "/admin/manage/reviews", label: "Reviews", icon: "star" },
        { href: "/notifications", label: "Inbox", icon: "bell" },
      ]
    : user?.role === "kitchen_staff"
      ? [
          { href: "/kitchen", label: "Kitchen", icon: "flame" },
          ...(user.can_verify_cash ? [{ href: "/kitchen/cash", label: "Cash desk", icon: "cash" as const }] : []),
          { href: "/notifications", label: "Inbox", icon: "bell" },
        ]
      : user?.role === "staff"
        ? [
            { href: "/staff", label: "Assigned tasks", icon: "grid" },
            { href: "/staff/history", label: "History", icon: "receipt" },
            ...(user.can_verify_cash ? [{ href: "/staff/cash", label: "Cash desk", icon: "cash" as const }] : []),
          ]
      : user?.role === "customer"
        ? [
            { href: "/", label: "Menu", icon: "dish" },
            { href: "/orders", label: "My orders", icon: "receipt" },
            { href: "/support", label: "Support", icon: "chat" },
            { href: "/reviews", label: "Reviews", icon: "star" },
            { href: "/notifications", label: "Inbox", icon: "bell" },
            { href: "/profile", label: "Profile", icon: "profile" },
          ]
        : [
            { href: "/", label: "Menu", icon: "dish" },
            { href: "/reviews", label: "Reviews", icon: "star" },
          ];

  function handleSignOut() {
    signOut();
    setOpen(false);
    router.push("/");
  }

  const showCart = (!user || user.role === "customer") && pathname !== "/cart" && pathname !== "/checkout";

  return (
    <>
      <a className="skip-link" href="#main-content">Skip to main content</a>
      <header className="site-header" onKeyDown={(event) => {
        if (event.key === "Escape" && open) {
          setOpen(false);
          menuToggle.current?.focus();
        }
      }}>
        <div className="site-header-inner">
          <Link className="site-brand" href="/" onClick={() => setOpen(false)} aria-label="Dhaba Express home">
            <span className="site-brand-mark" aria-hidden="true">D</span>
            <span>Dhaba <em>Express</em></span>
          </Link>
          <button
            ref={menuToggle}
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
                  <AppIcon name={item.icon} />
                  {item.label}
                </Link>
              );
            })}
            <div className="site-nav-auth">
              {!user && (
                <>
                  <Link className="site-signin-link" href="/login" onClick={() => setOpen(false)}>Sign in</Link>
                  <Link className="site-signup-link" href="/register" onClick={() => setOpen(false)}>Create account</Link>
                </>
              )}
              {user && (
                <>
                  <span className="site-nav-user">
                    <span className="site-avatar" aria-hidden="true">{initials(user.username)}</span>
                    <span>{user.username} · {roleLabel(user.role)}</span>
                  </span>
                  <button className="site-signout" type="button" onClick={handleSignOut}>Sign out</button>
                </>
              )}
            </div>
          </nav>
          <div className="site-actions">
            {!user && <Link className="site-signin-link" href="/login">Sign in</Link>}
            {!user && <Link className="site-signup-link" href="/register">Create account</Link>}
            {showCart && (
              <Link className="site-cart-link" href="/cart" aria-label={`Shopping bag, ${count} ${count === 1 ? "item" : "items"}`}>
                <AppIcon name="bag" />
                <span>Bag</span>
                <span className="site-cart-count">{count}</span>
              </Link>
            )}
            {user && (
              <>
                <Link className="site-user" href={user.role === "customer" ? "/profile" : roleHome(user.role)} aria-label={`${user.username}, ${roleLabel(user.role)}`}>
                  <span className="site-avatar" aria-hidden="true">{initials(user.username)}</span>
                  <span className="site-user-meta">
                    <span className="site-user-name">{user.username}</span>
                    <span className="site-user-role">{roleLabel(user.role)}</span>
                  </span>
                </Link>
                <button className="site-signout-desktop" type="button" onClick={handleSignOut}>Sign out</button>
              </>
            )}
          </div>
        </div>
      </header>
    </>
  );
}
