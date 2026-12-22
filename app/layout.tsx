import type { Metadata } from "next";
import type { ReactNode } from "react";
import { JetBrains_Mono, Space_Grotesk } from "next/font/google";
import { identity } from "@/lib/data";
import "./globals.css";

const spaceGrotesk = Space_Grotesk({
  variable: "--font-space",
  subsets: ["latin"],
  display: "swap",
});

const jetBrainsMono = JetBrains_Mono({
  variable: "--font-jetbrains-mono",
  subsets: ["latin"],
  display: "swap",
});

const description =
  "Aditya Giri is a Computer Science undergraduate at IIIT Hyderabad exploring systems, interfaces, and AI architecture.";

export const metadata: Metadata = {
  metadataBase: new URL(identity.domain),
  title: "Aditya Giri — Systems, Interfaces & AI Architecture",
  description,
  alternates: {
    canonical: "/",
  },
  openGraph: {
    type: "website",
    url: identity.domain,
    siteName: "Aditya Giri",
    title: "Aditya Giri — Systems, Interfaces & AI Architecture",
    description,
  },
  twitter: {
    card: "summary",
    title: "Aditya Giri — Systems, Interfaces & AI Architecture",
    description,
  },
  authors: [{ name: identity.name, url: identity.domain }],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${spaceGrotesk.variable} ${jetBrainsMono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
