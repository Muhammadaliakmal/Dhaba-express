import Link from "next/link";
import type { ReactNode } from "react";
import { AppIcon } from "@/components/ui";

/** Split-screen shell shared by the sign-in and registration pages. */
export function AuthShell({
  eyebrow,
  title,
  subtitle,
  workspace,
  children,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
  workspace?: string;
  children: ReactNode;
}) {
  return (
    <main className="auth-page">
      <div className="auth-shell">
        <aside className="auth-aside" aria-hidden="true">
          <span className="site-brand">
            <span className="site-brand-mark">D</span>
            <span>Dhaba <em>Express</em></span>
          </span>
          <div>
            <p className="eyebrow" style={{ color: "#f3c169" }}>Dhaba Express</p>
            {workspace ? <p className="auth-aside-headline">{workspace}</p> : <>
              <p className="auth-aside-headline">Good food, <em>made yours.</em></p>
              <p className="auth-aside-copy">One account for ordering, live tracking, and telling us how we did.</p>
              <ul className="auth-bullets">
                <li><span className="bullet-icon"><AppIcon name="dish" /></span><span>Customise every dish — portion, spice, and extras.</span></li>
                <li><span className="bullet-icon"><AppIcon name="clock" /></span><span>Follow your order from the stove to handover.</span></li>
                <li><span className="bullet-icon"><AppIcon name="receipt" /></span><span>Edit or cancel before the kitchen starts cooking.</span></li>
              </ul>
            </>}
          </div>
        </aside>
        <section className="auth-form">
          <Link className="site-brand auth-mobile-brand" href="/">
            <span className="site-brand-mark" aria-hidden="true">D</span>
            <span>Dhaba <em>Express</em></span>
          </Link>
          <p className="eyebrow">{eyebrow}</p>
          <h1 className="auth-title">{title}</h1>
          <p className="auth-sub">{subtitle}</p>
          {children}
        </section>
      </div>
    </main>
  );
}
