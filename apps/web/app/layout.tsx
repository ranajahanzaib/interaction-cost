import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "InteractionCost — Conversational Effort Intelligence",
  description: "Explore the observed patterns behind human–AI conversations.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
