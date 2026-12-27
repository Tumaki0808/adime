"use client";

import { Menu, X } from "lucide-react";
import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { identity, sectionLinks } from "@/lib/data";

export default function Navbar() {
  const pathname = usePathname();
  const [gridEnabled, setGridEnabled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const homeHref = (href: string) =>
    href.startsWith("/") || pathname === "/" ? href : `/${href}`;

  useEffect(() => {
    document.documentElement.classList.toggle("grid-on", gridEnabled);
    return () => document.documentElement.classList.remove("grid-on");
  }, [gridEnabled]);

  return (
    <header className="top-rail">
      <a
        aria-label="Aditya Giri — home"
        className="rail-brand"
        href={homeHref("#index")}
      >
        <span aria-hidden="true" className="rail-brand__mark" />
        <span className="rail-brand__name">ADITYA GIRI</span>
        <span className="rail-brand__domain">ADITYAGIRI.ME</span>
      </a>

      <nav aria-label="Primary navigation" className="rail-nav">
        {sectionLinks.map((link) => (
          <a className="rail-nav__link" href={homeHref(link.href)} key={link.href}>
            <span>{link.index}</span> {link.label}
          </a>
        ))}
      </nav>

      <div className="rail-actions">
        <button
          aria-pressed={gridEnabled}
          className="rail-grid-toggle"
          onClick={() => setGridEnabled((enabled) => !enabled)}
          type="button"
        >
          [GRID: {gridEnabled ? "ON" : "OFF"}]
        </button>
        <a
          aria-label="GitHub profile"
          className="rail-social"
          href={identity.github}
          rel="noreferrer"
          target="_blank"
        >
          GH ↗
        </a>
        <a
          aria-label="LinkedIn profile"
          className="rail-social"
          href={identity.linkedIn}
          rel="noreferrer"
          target="_blank"
        >
          IN ↗
        </a>
        <button
          aria-controls="mobile-navigation"
          aria-expanded={menuOpen}
          aria-label={menuOpen ? "Close navigation" : "Open navigation"}
          className="mobile-menu-toggle"
          onClick={() => setMenuOpen((open) => !open)}
          type="button"
        >
          {menuOpen ? (
            <X aria-hidden="true" size={17} />
          ) : (
            <Menu aria-hidden="true" size={17} />
          )}
        </button>
      </div>

      <nav
        aria-label="Mobile navigation"
        className="mobile-navigation"
        data-open={menuOpen}
        id="mobile-navigation"
      >
        {sectionLinks.map((link) => (
          <a
            href={homeHref(link.href)}
            key={link.href}
            onClick={() => setMenuOpen(false)}
          >
            <span>
              {link.index}
              {" // "}
            </span>
            {link.label}
          </a>
        ))}
        <div className="mobile-navigation__social">
          <a href={identity.github} rel="noreferrer" target="_blank">
            GITHUB ↗
          </a>
          <a href={identity.linkedIn} rel="noreferrer" target="_blank">
            LINKEDIN ↗
          </a>
        </div>
      </nav>
    </header>
  );
}
