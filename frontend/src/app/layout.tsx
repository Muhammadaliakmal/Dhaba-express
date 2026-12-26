import type { Metadata } from "next";
import { Suspense } from "react";
import { SiteHeader } from "@/components/site-header";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Dhaba Express | Fresh meals, ready for pickup", template: "%s | Dhaba Express" },
  description: "Explore the Dhaba Express menu, customize your meal, and place a cash order for pickup.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full">
        <Suspense fallback={<div className="site-header-placeholder" aria-hidden="true" />}>
          <SiteHeader />
        </Suspense>
        <div id="main-content" tabIndex={-1}>{children}</div>
      </body>
    </html>
  );
}
