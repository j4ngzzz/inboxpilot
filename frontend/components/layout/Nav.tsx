"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ThemeToggle } from "./ThemeToggle";
import { Envelope } from "@phosphor-icons/react";

const NAV_LINKS = [
  { href: "/dashboard", label: "Dashboard" },
] as const;

export function Nav() {
  const pathname = usePathname();

  return (
    <header
      className="sticky top-0 z-10 w-full"
      style={{
        background: "oklch(from var(--color-bg) l c h / 0.85)",
        backdropFilter: "blur(12px)",
        WebkitBackdropFilter: "blur(12px)",
        borderBottom: "1px solid var(--color-border-subtle)",
      }}
    >
      <div
        className="page-container flex items-center justify-between"
        style={{ height: 56 }}
      >
        {/* Logo */}
        <Link
          href="/"
          className="flex items-center gap-2 font-bold text-base"
          style={{ color: "var(--color-text-primary)" }}
        >
          <Envelope
            weight="fill"
            size={20}
            style={{ color: "var(--color-brand)" }}
            aria-hidden="true"
          />
          InboxPilot
        </Link>

        {/* Nav links + toggle */}
        <nav className="flex items-center gap-1" aria-label="Main navigation">
          {NAV_LINKS.map(({ href, label }) => {
            const isActive = pathname === href || pathname.startsWith(href + "/");
            return (
              <Link
                key={href}
                href={href}
                className="px-3 py-1.5 rounded text-sm font-medium transition-colors"
                style={{
                  color: isActive ? "var(--color-brand)" : "var(--color-text-secondary)",
                  background: isActive ? "var(--color-brand-subtle)" : "transparent",
                }}
                aria-current={isActive ? "page" : undefined}
              >
                {label}
              </Link>
            );
          })}
          <ThemeToggle />
        </nav>
      </div>
    </header>
  );
}
