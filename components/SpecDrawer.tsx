"use client";

import { X } from "lucide-react";
import { useEffect, useRef } from "react";
import BlueprintDiagram from "@/components/BlueprintDiagram";
import type { SystemStudy } from "@/lib/data";

interface SpecDrawerProps {
  system: SystemStudy | null;
  onClose: () => void;
}

export default function SpecDrawer({ system, onClose }: SpecDrawerProps) {
  const closeButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!system) return;

    const previousFocus =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const previousOverflow = document.body.style.overflow;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };

    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKeyDown);
    closeButtonRef.current?.focus();

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", onKeyDown);
      previousFocus?.focus();
    };
  }, [onClose, system]);

  if (!system) return null;

  return (
    <div
      className="drawer-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <aside
        aria-describedby="drawer-summary"
        aria-labelledby="drawer-title"
        aria-modal="true"
        className="spec-drawer"
        role="dialog"
      >
        <div className="spec-drawer__rail">
          <span>
            {system.id} / ARCHITECTURAL SPECIFICATION
          </span>
          <button
            aria-label="Close specification"
            className="drawer-close"
            onClick={onClose}
            ref={closeButtonRef}
            type="button"
          >
            <X aria-hidden="true" size={17} />
            CLOSE
          </button>
        </div>

        <div className="spec-drawer__body">
          <p className="drawer-overline">
            {system.category} / {system.year}
          </p>
          <h2 id="drawer-title">{system.name}</h2>
          <p className="drawer-summary" id="drawer-summary">
            {system.summary}
          </p>

          <div className="drawer-blueprint">
            <BlueprintDiagram
              title={`${system.name} full system schematic`}
              type={system.diagramType}
            />
            <span>FIG. {system.id.slice(-2)} / SYSTEM OVERVIEW</span>
          </div>

          <section className="drawer-section">
            <h3>PROBLEM STATEMENT</h3>
            <p>{system.problem}</p>
          </section>

          <section className="drawer-section">
            <h3>ARCHITECTURE NOTES</h3>
            <ol>
              {system.architectureNotes.map((note, index) => (
                <li key={note}>
                  <span>{String(index + 1).padStart(2, "0")}</span>
                  {note}
                </li>
              ))}
            </ol>
          </section>

          <section className="drawer-section">
            <h3>PERFORMANCE METRICS</h3>
            <div className="drawer-metrics">
              {system.metrics.map((metric) => (
                <div className="drawer-metric" key={metric.label}>
                  <strong>{metric.value}</strong>
                  <span>{metric.label}</span>
                </div>
              ))}
            </div>
          </section>

          <section className="drawer-section">
            <h3>DELIVERABLES</h3>
            <ul className="drawer-deliverables">
              {system.deliverables.map((deliverable) => (
                <li key={deliverable}>{deliverable}</li>
              ))}
            </ul>
          </section>

          <section className="drawer-section">
            <h3>TECHNICAL MATERIALS</h3>
            <div className="drawer-stack">
              {system.stack.map((item) => (
                <span key={item}>{item}</span>
              ))}
            </div>
          </section>
        </div>
      </aside>
    </div>
  );
}
