import Link from "next/link";
import { AppIcon } from "@/components/ui";

export default function NotFound() {
  return (
    <main className="page-shell page-shell-narrow">
      <div className="empty-state" style={{ marginTop: "2rem" }}>
        <div className="empty-icon"><AppIcon name="dish" /></div>
        <p className="eyebrow">404 · Page not found</p>
        <h1 style={{ fontSize: "1.5rem" }}>This dish isn&apos;t on the menu.</h1>
        <p>The page you were looking for may have moved, or the link may be out of date.</p>
        <Link className="btn btn-primary" href="/">Back to the menu</Link>
      </div>
    </main>
  );
}
