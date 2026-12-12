import type { Metadata } from "next";
import localFont from "next/font/local";
import { connection } from "next/server";
import type { ReactNode } from "react";

import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { ApolloWrapper } from "@/lib/apollo/ApolloWrapper";
import { AuthProvider } from "@/lib/auth/AuthProvider";
import { RuntimeConfigProvider } from "@/lib/runtime-config/client";
import { getPublicRuntimeConfig } from "@/lib/runtime-config/server";

import "./globals.css";

// Brand typeface (Acentria brand rules). Aptos has no 500 or 800 cut, so
// font-medium resolves to Regular and font-extrabold to Bold.
const aptos = localFont({
  src: [
    { path: "./fonts/Aptos.ttf", weight: "400", style: "normal" },
    { path: "./fonts/Aptos-Italic.ttf", weight: "400", style: "italic" },
    { path: "./fonts/Aptos-SemiBold.ttf", weight: "600", style: "normal" },
    { path: "./fonts/Aptos-SemiBold-Italic.ttf", weight: "600", style: "italic" },
    { path: "./fonts/Aptos-Bold.ttf", weight: "700", style: "normal" },
    { path: "./fonts/Aptos-Bold-Italic.ttf", weight: "700", style: "italic" },
  ],
  variable: "--font-aptos",
  display: "swap",
  fallback: ["Arial", "Helvetica", "sans-serif"],
});

export const metadata: Metadata = {
  title: { default: "Board Portal", template: "%s · Board Portal" },
  description: "Secure board and committee portal",
  robots: { index: false, follow: false },
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  // Render every page per request: the CSP nonce (src/proxy.ts) and the runtime
  // URLs below must come from the live request and environment, not the build.
  await connection();
  const runtimeConfig = getPublicRuntimeConfig();
  return (
    <html lang="en-GB" className={aptos.variable}>
      <body>
        <RuntimeConfigProvider value={runtimeConfig}>
          <ApolloWrapper>
            <AuthProvider>
              <TooltipProvider>{children}</TooltipProvider>
            </AuthProvider>
            <Toaster />
          </ApolloWrapper>
        </RuntimeConfigProvider>
      </body>
    </html>
  );
}
