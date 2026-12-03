"use client";

import React from "react";
import Link from "next/link";

export default function Home() {
  return (
    <div className="min-h-screen flex flex-col">
      {/* ── header / nav ── */}
      <header className="sticky top-0 z-50 backdrop-blur-xs bg-[#0B0D10]/80 border-b border-[#29313A]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-[#65A9FF] flex items-center justify-center text-black font-bold text-lg shadow-lg shadow-[#65A9FF]/20">
              F
            </div>
            <span className="text-xl font-semibold tracking-tight">FORMNEXA</span>
          </div>
          <nav className="flex items-center gap-6 text-sm">
            <a href="#home" className="hover:text-[#65A9FF] transition-colors relative group">
              Home
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-[#65A9FF] transition-all group-hover:w-full" />
            </a>
            <a href="#explore" className="hover:text-[#65A9FF] transition-colors relative group">
              Explore
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-[#65A9FF] transition-all group-hover:w-full" />
            </a>
            <a href="#categories" className="hover:text-[#65A9FF] transition-colors relative group">
              Kategorie
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-[#65A9FF] transition-all group-hover:w-full" />
            </a>
            <a href="#collections" className="hover:text-[#65A9FF] transition-colors relative group">
              Kolekce
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-[#65A9FF] transition-all group-hover:w-full" />
            </a>
          </nav>
        </div>
      </header>

      {/* ── hero / search ── */}
      <section id="home" className="relative overflow-hidden">
        <div
          className="absolute inset-0 bg-gradient-to-b from-[#65A9FF]/5 via-transparent to-[#0B0D10]"
          aria-hidden="true"
        />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-20 lg:py-28 text-center">
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight leading-tight">
            Objevujte <span className="text-[#65A9FF]">3D modely</span>
          </h1>
          <p className="mt-4 text-base sm:text-lg text-[#98A3AF] max-w-2xl mx-auto">
            Profesní platforma pro vyhledávání, prohlížení a 3D výzobení modelů.
            Knihovna tworby, tiskáren a inženýrských nástrojů.
          </p>

          {/* Search */}
          <form
            action="/explore"
            className="mt-8 max-w-2xl mx-auto relative"
            onSubmit={(e) => e.preventDefault()}
          >
            <div className="flex items-center gap-3 bg-[#171C22] border border-[#29313A] rounded-xl px-4 py-3 shadow-lg shadow-[#0B0D10]/30 focus-within:border-[#65A9FF] focus-within:ring-2 focus-within:ring-[#65A9FF]/20 transition-all">
              <svg
                className="w-5 h-5 text-[#98A3AF] shrink-0"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <circle cx="11" cy="11" r="7" />
                <line x1="21" y1="21" x2="16.65" y2="16.65" />
              </svg>
              <input
                type="text"
                placeholder="Hledejte model… (např. elektronika, mechanika…)"
                className="w-full bg-transparent outline-none text-sm placeholder:text-[#98A3AF]"
              />
              <button
                type="submit"
                className="bg-[#65A9FF] hover:bg-[#7fa3ff] text-black font-medium rounded-lg px-5 py-2.5 text-sm transition-colors"
              >
                Hledat
              </button>
            </div>
            <p className="mt-2 text-xs text-[#98A3AF]">
              Hledáte: elektronika · mechanické inženýrství · workshop · domácnost · robotics
            </p>
          </form>
        </div>
      </section>

      {/* ── features / intro ── */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-12 sm:pb-16">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
          {[
            {
              icon: "🔍",
              title: "Hledání",
              text: "Hledejte podle názvu, popisu, kategorie a typu souboru.",
            },
            {
              icon: "📦",
              title: "Knihovna modelů",
              text: "Tisíce 3D modelů pro tisk, rebor a inženýrske využitie.",
            },
            {
              icon: "🧊",
              title: "3D náhled",
              text: "Interaktivní prezentácia v prohlížeči cez WebGL.",
            },
            {
              icon: "🖨️",
              title: "Tiskarne",
              text: "Integracia s 3D tiskárnami a automatizovaným tlačením.",
            },
          ].map((f) => (
            <div
              key={f.title}
              className="bg-[#171C22] border border-[#29313A] rounded-xl p-4 sm:p-5 hover:border-[#65A9FF]/40 hover:shadow-lg hover:shadow-[#65A9FF]/5 transition-all cursor-default"
            >
              <div className="text-2xl mb-2">{f.icon}</div>
              <h3 className="font-semibold text-sm">{f.title}</h3>
              <p className="mt-1 text-xs text-[#98A3AF]">{f.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── categories & collections ── */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-12 sm:pb-16 grid lg:grid-cols-2 gap-6 sm:gap-8">
        {/* Categories */}
        <div className="rounded-2xl border border-[#29313A] overflow-hidden">
          <div className="px-4 py-3 border-b border-[#29313A] bg-[#171C22]">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-[#98A3AF]">
              Kategorie
            </h2>
          </div>
          <div className="grid sm:grid-cols-2 gap-2 sm:gap-3 p-4 sm:p-5">
            {[
              "Elektronika",
              "Mechanical Engineering",
              "Workshop",
              "Home & Living",
              "Robotics",
              "Tools",
              "Pedalboard",
              "Arduino",
            ].map((cat) => (
              <Link
                key={cat}
                href={`/explore?category=${encodeURIComponent(cat)}`}
                className="flex items-center gap-3 p-3 rounded-lg hover:bg-[#1D242C] transition-colors group"
              >
                <span className="w-9 h-9 rounded-lg bg-[#1D242C] flex items-center justify-center text-sm group-hover:bg-[#65A9FF] group-hover:text-black transition-colors">
                  {cat.charAt(0)}
                </span>
                <span className="text-sm font-medium text-[#F1F4F7]">{cat}</span>
              </Link>
            ))}
          </div>
        </div>

        {/* Collections */}
        <div className="rounded-2xl border border-[#29313A] overflow-hidden">
          <div className="px-4 py-3 border-b border-[#29313A] bg-[#171C22]">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-[#98A3AF]">
              Kolekce
            </h2>
          </div>
          <div className="p-4 sm:p-5">
            {[
              { img: "📡", title: "Elektronika", count: "128 modely" },
              { img: "⚙️", title: "Mechanical Engineering", count: "342 modely" },
              { img: "🔧", title: "Workshop", count: "87 modely" },
              { img: "🏡", title: "Home & Living", count: "56 modely" },
              { img: "🤖", title: "Robotics", count: "41 modely" },
              { img: "🔩", title: "Tools", count: "156 modely" },
            ].map((c) => (
              <Link
                key={c.title}
                href={`/explore?collection=${encodeURIComponent(c.title)}`}
                className="flex items-center gap-4 p-3 rounded-lg hover:bg-[#1D242C] transition-colors group"
              >
                <span className="text-2xl group-hover:scale-110 transition-transform">{c.img}</span>
                <div className="flex-1">
                  <h3 className="font-medium text-sm text-[#F1F4F7]">{c.title}</h3>
                  <p className="text-xs text-[#98A3AF]">{c.count}</p>
                </div>
                <span className="text-xs text-[#65A9FF] font-medium opacity-0 group-hover:opacity-100 transition-opacity">
                  zobrazit
                </span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* ── footer ── */}
      <footer className="border-t border-[#29313A] mt-auto">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-[#98A3AF]">
          <p>© 2026 FORMNEXA — 3D Model Discovery Platform</p>
          <p className="flex items-center gap-2">
            Vylepšené: FastAPI · PostgreSQL · SQLAlchemy · Alembic · Next.js · Three.js
          </p>
        </div>
      </footer>
    </div>
  );
}
