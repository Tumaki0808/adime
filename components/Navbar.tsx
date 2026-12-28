"use client";

import { Menu, X } from "lucide-react";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { identity, sectionLinks } from "@/lib/data";

export default function Navbar() {
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);
  const homeHref = (href: string) =>
    href.startsWith("/") || pathname === "/" ? href : `/${href}`;

  return (
    <header className="site-nav">
      <a
        aria-label={`${identity.name} — home`}
        className="site-nav__brand"
        href={homeHref("#home")}
      >
        <span aria-hidden="true" className="site-nav__mark" />
        {identity.name}
      </a>

      <nav aria-label="Primary navigation" className="site-nav__links">
        {sectionLinks.map((link) => (
          <a
            className={
              link.href === "/phil"
                ? "site-nav__link site-nav__link--featured"
                : "site-nav__link"
            }
            href={homeHref(link.href)}
            key={link.href}
          >
            {link.label}
          </a>
        ))}
      </nav>

      <button
        aria-controls="mobile-site-navigation"
        aria-expanded={menuOpen}
        aria-label={menuOpen ? "Close navigation" : "Open navigation"}
        className="site-nav__toggle"
        onClick={() => setMenuOpen((open) => !open)}
        type="button"
      >
        {menuOpen ? (
          <X aria-hidden="true" size={18} />
        ) : (
          <Menu aria-hidden="true" size={18} />
        )}
      </button>

      <nav
        aria-label="Mobile navigation"
        className="site-nav__mobile"
        data-open={menuOpen}
        id="mobile-site-navigation"
      >
        {sectionLinks.map((link) => (
          <a
            href={homeHref(link.href)}
            key={link.href}
            onClick={() => setMenuOpen(false)}
          >
            {link.label}
          </a>
        ))}
      </nav>
    </header>
  );
}
