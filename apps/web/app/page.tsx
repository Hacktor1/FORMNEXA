import Link from "next/link";

const categories = [
  { name: "Elektronika", slug: "electronics" },
  { name: "Strojírenství", slug: "mechanical-engineering" },
  { name: "Pracovna", slug: "workshop" },
  { name: "Domácnost", slug: "home-living" },
  { name: "Robotika", slug: "robotics" },
  { name: "Nástroje", slug: "tools" },
];

const features = [
  {
    icon: "🔍",
    title: "Hledání",
    text: "Hledejte podle názvu, popisu nebo URL modelu.",
  },
  {
    icon: "🗂️",
    title: "Kategorie",
    text: "Procházejte modely podle kategorií a kombinujte filtr s hledáním.",
  },
  {
    icon: "🧩",
    title: "Metadata",
    text: "U každého modelu název, popis a kategorie.",
  },
  {
    icon: "⚙️",
    title: "Otevřená API",
    text: "Stačí /api/models; /healthz hlásí stav služby.",
  },
];

export default function Home() {
  return (
    <div className="min-h-screen flex flex-col">
      {/* ── header / nav ── */}
      <header className="sticky top-0 z-50 backdrop-blur bg-[#0B0D10]/80 border-b border-[#29313A]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-[#65A9FF] flex items-center justify-center text-black font-bold text-lg shadow-lg shadow-[#65A9FF]/20">
              F
            </div>
            <Link href="/" className="text-xl font-semibold tracking-tight">
              FORMNEXA
            </Link>
          </div>
          <nav className="flex items-center gap-6 text-sm">
            <Link
              href="/#home"
              className="hover:text-[#65A9FF] transition-colors relative group"
            >
              Domů
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-[#65A9FF] transition-all group-hover:w-full" />
            </Link>
            <Link
              href="/explore"
              className="hover:text-[#65A9FF] transition-colors relative group"
            >
              Prohledávat
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-[#65A9FF] transition-all group-hover:w-full" />
            </Link>
            <Link
              href="/#categories"
              className="hover:text-[#65A9FF] transition-colors relative group"
            >
              Kategorie
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-[#65A9FF] transition-all group-hover:w-full" />
            </Link>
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
            Platforma pro vyhledávání, prohlížení a zobrazení 3D modelů.
            Knihovna pro tvorbu, tiskáře a inženýrské nástroje.
          </p>

          {/* Search: native GET form, no JavaScript required. */}
          <form
            action="/explore"
            method="get"
            className="mt-8 max-w-2xl mx-auto relative"
          >
            <label htmlFor="model-search" className="sr-only">
              Hledat model
            </label>
            <div className="flex items-center gap-3 bg-[#171C22] border border-[#29313A] rounded-xl px-4 py-3 shadow-lg shadow-[#0B0D10]/30 focus-within:border-[#65A9FF] focus-within:ring-2 focus-within:ring-[#65A9FF]/20 transition-all">
              <svg
                className="w-5 h-5 text-[#98A3AF] shrink-0"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
                aria-hidden="true"
              >
                <circle cx="11" cy="11" r="7" />
                <line x1="21" y1="21" x2="16.65" y2="16.65" />
              </svg>
              <input
                id="model-search"
                name="q"
                type="text"
                placeholder="Hledejte model… (např. robot, rack)"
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
              Kategorie: elektronika · strojírenství · pracovna · domácnost ·
              robotika · nástroje
            </p>
          </form>
        </div>
      </section>

      {/* ── features / intro ── */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-12 sm:pb-16">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
          {features.map((feature) => (
            <div
              key={feature.title}
              className="bg-[#171C22] border border-[#29313A] rounded-xl p-4 sm:p-5 hover:border-[#65A9FF]/40 hover:shadow-lg hover:shadow-[#65A9FF]/5 transition-all cursor-default"
            >
              <div className="text-2xl mb-2" aria-hidden="true">
                {feature.icon}
              </div>
              <h3 className="font-semibold text-sm">{feature.title}</h3>
              <p className="mt-1 text-xs text-[#98A3AF]">{feature.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── categories ── */}
      <section
        id="categories"
        className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-12 sm:pb-16"
      >
        <div className="rounded-2xl border border-[#29313A] overflow-hidden">
          <div className="px-4 py-3 border-b border-[#29313A] bg-[#171C22]">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-[#98A3AF]">
              Kategorie
            </h2>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2 sm:gap-3 p-4 sm:p-5">
            {categories.map((category) => (
              <Link
                key={category.slug}
                href={`/explore?category=${encodeURIComponent(category.slug)}`}
                className="flex items-center gap-3 p-3 rounded-lg hover:bg-[#1D242C] transition-colors group"
              >
                <span className="w-9 h-9 rounded-lg bg-[#1D242C] flex items-center justify-center text-sm group-hover:bg-[#65A9FF] group-hover:text-black transition-colors">
                  {category.name.charAt(0)}
                </span>
                <span className="text-sm font-medium text-[#F1F4F7]">
                  {category.name}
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
            FastAPI · PostgreSQL · SQLAlchemy · Alembic · Next.js
          </p>
        </div>
      </footer>
    </div>
  );
}
