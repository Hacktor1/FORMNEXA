import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FORMNEXA — Objevujte 3D modely",
  description: "Platforma pro objevování, vyhledávání a prohlížení 3D modelů.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="cs">
      <body className="bg-[#0B0D10] text-[#F1F4F7] antialiased">
        {children}
      </body>
    </html>
  );
}
