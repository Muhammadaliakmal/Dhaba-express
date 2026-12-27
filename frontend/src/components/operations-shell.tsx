"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, Suspense, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { api, ApiRequestError, isTemporaryApiFailure, messageOf, type User } from "@/lib/api";
import { initials, roleLabel } from "@/lib/format";
import { signOut, useUser } from "@/lib/shop";
import { canUseCashDesk, MANAGEMENT_SECTIONS, roleHome, WORKSPACES, type WorkspaceRole } from "@/lib/workspaces";
import { Alert, LoadingBlock } from "./ui";

const Operator = createContext<User | null>(null);

export function useOperator() {
  const user = useContext(Operator);
  if (!user) throw new Error("This screen requires an operations workspace");
  return user;
}

export function OperationsLayout({ role, children }: { role: WorkspaceRole; children: ReactNode }) {
  return <Suspense fallback={<LoadingBlock label="Opening dashboard…" />}><WorkspaceRoute role={role}>{children}</WorkspaceRoute></Suspense>;
}

function WorkspaceRoute({ role, children }: { role: WorkspaceRole; children: ReactNode }) {
  const pathname = usePathname();
  const session = useUser();
  const workspace = WORKSPACES[role];
  if (pathname === `${workspace.root}/login`) return children;
  if (session === undefined) return <LoadingBlock label="Checking session…" />;
  return <WorkspaceAccess key={session?.id ?? "guest"} role={role} signedIn={!!session}>{children}</WorkspaceAccess>;
}

function WorkspaceAccess({ role, signedIn, children }: { role: WorkspaceRole; signedIn: boolean; children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { root, title } = WORKSPACES[role];
  const login = `${root}/login?next=${encodeURIComponent(pathname)}`;
  const [user, setUser] = useState<User | null>(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const verified = useRef(false);

  useEffect(() => {
    if (!signedIn) {
      router.replace(login);
      return;
    }
    let active = true;
    const check = () => {
      api.profile().then((profile) => {
        if (active) { verified.current = true; setUser(profile); setError(""); }
      }).catch((err: unknown) => {
        if (!active) return;
        if (err instanceof ApiRequestError && err.status === 401) {
          signOut();
          router.replace(login);
          return;
        }
        if (verified.current && isTemporaryApiFailure(err)) return;
        verified.current = false;
        setUser(null);
        setError(messageOf(err, "Could not check access to this dashboard."));
      });
    };
    check();
    window.addEventListener("focus", check);
    window.addEventListener("online", check);
    return () => {
      active = false;
      window.removeEventListener("focus", check);
      window.removeEventListener("online", check);
    };
  }, [signedIn, login, retry, router]);

  function leave() {
    signOut();
    router.replace(`${root}/login`);
  }

  if (error || (user && user.role !== role)) {
    return (
      <main className="page-shell page-shell-narrow">
        <h1>{title} access</h1>
        <Alert>{error || "Your account does not have permission to open this dashboard."}</Alert>
        <div className="mt-4 flex flex-wrap gap-2">
          {error && <button className="btn btn-secondary" onClick={() => { setError(""); setRetry((n) => n + 1); }}>Try again</button>}
          {user && <Link className="btn btn-secondary" href={roleHome(user.role)}>Go to your dashboard</Link>}
          <button className="btn btn-primary" onClick={leave}>Sign in with another account</button>
        </div>
      </main>
    );
  }
  if (!user) return <main className="page-shell"><LoadingBlock label={signedIn ? "Checking access…" : "Opening sign in…"} /></main>;

  return <Operator.Provider value={user}><WorkspaceFrame role={role} user={user} onSignOut={leave}>{children}</WorkspaceFrame></Operator.Provider>;
}

function WorkspaceFrame({ role, user, onSignOut, children }: { role: WorkspaceRole; user: User; onSignOut: () => void; children: ReactNode }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const { root, title } = WORKSPACES[role];
  const nav = role === "admin"
    ? [[root, "Overview"], ["/admin/orders", "Orders"], ["/admin/cash", "Cash desk"], ["/admin/support", "Support tickets"],
      ...MANAGEMENT_SECTIONS.map(([id, label]) => [`/admin/manage/${id}`, label])]
    : [[root, role === "staff" ? "Assigned tasks" : "Kitchen board"],
      ...(role === "staff" ? [["/staff/history", "Task and order history"]] : []),
      ...(canUseCashDesk(user) ? [[`${root}/cash`, "Cash desk"]] : [])];

  return (
    <div className="operations" data-workspace={role}>
      <a className="skip-link" href="#workspace-content">Skip to dashboard content</a>
      <header className="operations-header">
        <Link className="site-brand" href={root}><span className="site-brand-mark" aria-hidden="true">D</span>Dhaba <em>Express</em></Link>
        <span className="operations-portal">{title}</span>
        <div className="operations-account">
          <span className="operations-avatar" aria-hidden="true">{initials(user.username)}</span>
          <span className="operations-account-name">{user.username}<small>{roleLabel(user.role)}</small></span>
          <button className="btn btn-secondary btn-sm" onClick={onSignOut}>Sign out</button>
        </div>
        <button className="btn btn-secondary btn-sm operations-toggle" aria-expanded={open} aria-controls="workspace-navigation" onClick={() => setOpen(!open)}>
          {open ? "Close menu" : "Menu"}
        </button>
      </header>
      <div className="operations-body">
        <nav id="workspace-navigation" aria-label={`${title} navigation`} className="operations-nav" data-open={open}>
          {nav.map(([href, label]) => (
            <Link key={href} href={href} aria-current={pathname === href ? "page" : undefined} onClick={() => setOpen(false)}>{label}</Link>
          ))}
          {role !== "staff" && <Link href="/notifications" onClick={() => setOpen(false)}>Inbox</Link>}
          {role === "admin" && <Link href="/" onClick={() => setOpen(false)}>View storefront</Link>}
        </nav>
        <div id="workspace-content" className="operations-content" tabIndex={-1}>{children}</div>
      </div>
    </div>
  );
}
