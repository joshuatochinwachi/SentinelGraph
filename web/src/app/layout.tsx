import type { Metadata } from "next";
import "./globals.css";
import { DisclaimerBar, NavHeader } from "@/components/ui";

export const metadata: Metadata = {
  title: "SentinelGraph — Ethereum Wallet Intelligence",
  description:
    "Deterministic blockchain wallet intelligence, behavioural risk scoring, and grounded AI investigation.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen flex flex-col bg-sg-bg text-sg-text antialiased">
        <NavHeader />
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">{children}</main>
        <DisclaimerBar />
      </body>
    </html>
  );
}
