import "./globals.css";
import type { ReactNode } from "react";
import { Inter, JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";

const inter = Inter({ subsets: ["latin"], weight: ["400", "500", "600", "700"], variable: "--font-inter", display: "swap" });
const jakarta = Plus_Jakarta_Sans({ subsets: ["latin"], weight: ["700", "800"], variable: "--font-jakarta", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], weight: ["500"], variable: "--font-mono", display: "swap" });

export const metadata = {
  title: "Medihelp Capacity Intelligence",
  description: "Capacidad hospitalaria con gemelos digitales para la Clínica Medihelp.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es" className={`${inter.variable} ${jakarta.variable} ${mono.variable}`}>
      <body className="bg-surface text-text-primary font-body antialiased min-h-screen">{children}</body>
    </html>
  );
}
