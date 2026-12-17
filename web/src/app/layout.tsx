import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { DisclaimerBar, NavHeader } from "@/components/ui";
import { LenisProvider } from "@/components/LenisProvider";
import { MouseGradientBackground } from "@/components/MouseGradientBackground";

const inter = Inter({ subsets: ["latin"], variable: "--sg-font-sans" });
const jetbrains = JetBrains_Mono({ subsets: ["latin"], variable: "--sg-font-mono" });

export const metadata: Metadata = {
  title: "SentinelGraph | Ethereum Wallet Intelligence",
  description:
    "Deterministic blockchain wallet intelligence, behavioural risk scoring, and grounded AI investigation.",
  icons: {
    icon: [{ url: "/sg-logo.png", type: "image/jpeg" }],
    shortcut: ["/sg-logo.png"],
    apple: [{ url: "/sg-logo.png" }],
  },
};

export const viewport: Viewport = {
  themeColor: "#050505",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`dark ${inter.variable} ${jetbrains.variable}`}
      suppressHydrationWarning
    >
      <body className="min-h-screen flex flex-col bg-[#050505] text-sg-text antialiased relative">
        <MouseGradientBackground />
        <LenisProvider>
          <div className="relative z-10 min-h-screen flex flex-col">
            <NavHeader />
            <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
              {children}
            </main>
            <DisclaimerBar />
          </div>
        </LenisProvider>
      </body>
    </html>
  );
}
