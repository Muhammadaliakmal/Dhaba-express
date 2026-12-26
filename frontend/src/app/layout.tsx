import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Dhaba Express",
  description: "Order Dhaba Express for pickup or delivery.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full">{children}</body>
    </html>
  );
}
