"use client";

import { Check, Copy } from "lucide-react";
import { useEffect, useState } from "react";
import { identity } from "@/lib/data";

type CopyState = "copied" | "error" | null;

export default function ContactSection() {
  const [copyState, setCopyState] = useState<CopyState>(null);
  const [currentYear, setCurrentYear] = useState<number | null>(null);

  useEffect(() => {
    const timeout = window.setTimeout(
      () => setCurrentYear(new Date().getFullYear()),
      0,
    );
    return () => window.clearTimeout(timeout);
  }, []);

  useEffect(() => {
    if (!copyState) return;
    const timeout = window.setTimeout(() => setCopyState(null), 2000);
    return () => window.clearTimeout(timeout);
  }, [copyState]);

  async function copyDomain() {
    try {
      await navigator.clipboard.writeText(identity.domain);
      setCopyState("copied");
    } catch {
      setCopyState("error");
    }
  }

  return (
    <footer
      aria-labelledby="contact-title"
      className="contact-monolith"
      id="contact"
    >
      <div className="section-rail">
        <h2 className="section-index">05 // CONTACT</h2>
        <p>OPEN CHANNEL / HYDERABAD, IN</p>
      </div>

      <div className="contact-heading">
        <p>FOR THE NEXT SYSTEM WORTH BUILDING</p>
        <h2 id="contact-title">
          LET&apos;S ARCHITECT
          <br />
          SOMETHING REAL.
        </h2>
      </div>

      <div className="contact-strip">
        <a
          className="contact-cell contact-cell--linkedin"
          href={identity.linkedIn}
          rel="noreferrer"
          target="_blank"
        >
          <span className="contact-cell__index">01 // LINKEDIN</span>
          <span className="contact-cell__target">
            in/aditya-giri-544975300 <span aria-hidden="true">↗</span>
          </span>
        </a>
        <a
          className="contact-cell contact-cell--github"
          href={identity.github}
          rel="noreferrer"
          target="_blank"
        >
          <span className="contact-cell__index">02 // GITHUB</span>
          <span className="contact-cell__target">
            github.com/Tumaki0808 <span aria-hidden="true">↗</span>
          </span>
        </a>
        <button
          aria-label={
            copyState === "copied"
              ? "Copied to clipboard"
              : "Copy domain to clipboard"
          }
          className="contact-cell contact-cell--domain"
          onClick={copyDomain}
          type="button"
        >
          <span className="contact-cell__index">03 // DOMAIN</span>
          <span className="contact-cell__target">
            {copyState === "copied" ? (
              <>
                <Check aria-hidden="true" size={15} />
                COPIED TO CLIPBOARD
              </>
            ) : copyState === "error" ? (
              "CLIPBOARD UNAVAILABLE"
            ) : (
              <>
                {identity.displayDomain}
                <Copy aria-hidden="true" size={14} />
              </>
            )}
          </span>
        </button>
      </div>

      <p aria-live="polite" className="copy-status" role="status">
        {copyState === "error" ? `Copy failed. Visit ${identity.domain}` : ""}
      </p>

      <div className="colophon">
        <span>© {currentYear ?? "—"} ADITYA GIRI</span>
        <span>BUILT WITH NEXT.JS <i aria-hidden="true">•</i> ZERO GRADIENTS</span>
        <a href="#index">BACK TO TOP ↑</a>
      </div>
    </footer>
  );
}
