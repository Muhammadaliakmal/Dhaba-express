import Link from "next/link";
import type { ReactNode } from "react";
import { dishVisual, type BadgeTone } from "@/lib/format";

/** Decorative dish tile keyed off the dish name (no image assets needed). */
export function DishVisual({ name, size = "md", badge }: { name: string; size?: "sm" | "md"; badge?: string }) {
  const { emoji, tone } = dishVisual(name);
  if (size === "sm") {
    return <span className="dish-visual dish-visual-sm" data-tone={tone} aria-hidden="true">{emoji}</span>;
  }
  return (
    <div className="dish-visual" data-tone={tone} aria-hidden="true">
      {badge && <span className="dish-visual-badge">{badge}</span>}
      <span>{emoji}</span>
    </div>
  );
}

export function Stars({ rating, large = false }: { rating: number; large?: boolean }) {
  const rounded = Math.round(rating);
  return (
    <span className={`stars${large ? " stars-lg" : ""}`} role="img" aria-label={`${rating} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((star) => (
        <span key={star} aria-hidden="true" className={star <= rounded ? "on" : undefined}>★</span>
      ))}
    </span>
  );
}

export function StatusBadge({ tone = "neutral", children }: { tone?: BadgeTone; children: ReactNode }) {
  return (
    <span className="badge" data-tone={tone}>
      <span className="dot" aria-hidden="true" />
      {children}
    </span>
  );
}

export function PageHeader({
  eyebrow,
  title,
  subtitle,
  back,
  actions,
}: {
  eyebrow?: string;
  title: string;
  subtitle?: string;
  back?: { href: string; label: string };
  actions?: ReactNode;
}) {
  return (
    <>
      {(back || actions) && (
        <div className="topbar">
          {back ? <Link className="back-link" href={back.href}>← {back.label}</Link> : <span />}
          {actions && <div className="page-actions">{actions}</div>}
        </div>
      )}
      <header className="page-head">
        <div>
          {eyebrow && <p className="eyebrow">{eyebrow}</p>}
          <h1 className="page-title">{title}</h1>
          {subtitle && <p className="page-sub">{subtitle}</p>}
        </div>
      </header>
    </>
  );
}

export function LoadingBlock({ label }: { label: string }) {
  return (
    <p role="status" className="loading-row">
      <span className="spinner" aria-hidden="true" />
      {label}
    </p>
  );
}

export function EmptyState({ icon = "🍽️", title, children }: { icon?: string; title: string; children?: ReactNode }) {
  return (
    <div className="empty-state">
      <div className="empty-icon" aria-hidden="true">{icon}</div>
      <h2>{title}</h2>
      {children}
    </div>
  );
}

export function Alert({ children }: { children: ReactNode }) {
  return <p role="alert">{children}</p>;
}

export function Notice({ tone = "green", children }: { tone?: "green" | "amber" | "red"; children: ReactNode }) {
  const toneClass = tone === "amber" ? " notice-amber" : tone === "red" ? " notice-red" : "";
  return (
    <p className={`notice${toneClass}`} role="status">
      <span className="notice-icon" aria-hidden="true">{tone === "red" ? "⚠" : tone === "amber" ? "⏳" : "✓"}</span>
      <span>{children}</span>
    </p>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <span aria-hidden="true" className={`skeleton ${className ?? ""}`} />;
}
