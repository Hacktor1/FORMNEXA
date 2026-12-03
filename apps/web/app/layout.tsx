import type { Metadata } from "next";
import { Inter } from "next/font/google";

const inter = Inter({ subsets: ["latin"], display: "swap", variable: "--font-inter" });

export const metadata: Metadata = {
  title: "FORMNEXA — Objevujte 3D modely",
  description: "Profesní platforma pro objevování, vyhledávání a prohlížení 3D modelů.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="cs" className={inter.variable}>
      <body className="bg-[#0B0D10] text-[#F1F4F7] antialiased">{children}</body>
    </html>
  );
}
