"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Phone } from "lucide-react";

const links = [
  { name: "Overview", href: "/" },
  { name: "How it works", href: "/#how-it-works" },
  { name: "Impact", href: "/impact" },
  { name: "Dashboard", href: "/dashboard" },
];

export function MarketingNav() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[var(--dhwani-navy)] text-white">
            <Phone className="h-4 w-4" />
          </span>
          <span className="text-lg font-bold tracking-tight text-[var(--dhwani-navy)]">
            Dhwani
          </span>
        </Link>

        <nav className="hidden items-center gap-8 md:flex">
          {links.map((link) => {
            const active =
              link.href === "/"
                ? pathname === "/"
                : pathname === link.href || pathname.startsWith(link.href + "/");
            return (
              <Link
                key={link.name}
                href={link.href}
                className={`text-sm font-medium transition-colors ${
                  active ? "text-[var(--dhwani-navy)]" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {link.name}
              </Link>
            );
          })}
        </nav>

        <Link
          href="/dashboard"
          className="rounded-full bg-[var(--dhwani-navy)] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-slate-800 transition-colors"
        >
          Open console
        </Link>
      </div>
    </header>
  );
}
