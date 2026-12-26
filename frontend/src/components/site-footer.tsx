import Link from "next/link";

const footerLinks = [
  { href: "/", label: "Menu" },
  { href: "/reviews", label: "Reviews" },
  { href: "/orders", label: "My orders" },
  { href: "/support", label: "Support" },
  { href: "/login", label: "Sign in" },
];

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="site-footer-inner">
        <div className="site-footer-brand">
          <Link className="site-brand" href="/" aria-label="Dhaba Express home">
            <span className="site-brand-mark" aria-hidden="true">D</span>
            <span>Dhaba <em>Express</em></span>
          </Link>
          <p>Fresh desi comfort food, cooked to order and packed with care. Order for pickup, or delivery where available.</p>
        </div>
        <nav className="site-footer-links" aria-label="Footer navigation">
          {footerLinks.map((link) => (
            <Link key={link.href} href={link.href}>{link.label}</Link>
          ))}
        </nav>
        <p className="site-footer-meta">
          © {new Date().getFullYear()} Dhaba Express · Cash payments are verified at the counter or on delivery. Prices in PKR.
        </p>
      </div>
    </footer>
  );
}
