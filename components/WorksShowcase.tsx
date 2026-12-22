"use client";

import { useMemo, useState } from "react";
import BlueprintDiagram from "@/components/BlueprintDiagram";
import Crosshairs from "@/components/Crosshairs";
import SpecDrawer from "@/components/SpecDrawer";
import {
  systemStudies,
  type SystemStudy,
  type WorkCategory,
} from "@/lib/data";

type CategoryFilter = "ALL" | WorkCategory;

const categories: readonly CategoryFilter[] = [
  "ALL",
  "AI Infra",
  "Design Systems",
  "Retrieval",
  "Real-Time",
];

export default function WorksShowcase() {
  const [activeCategory, setActiveCategory] = useState<CategoryFilter>("ALL");
  const [selectedSystem, setSelectedSystem] = useState<SystemStudy | null>(null);

  const visibleSystems = useMemo(
    () =>
      activeCategory === "ALL"
        ? systemStudies
        : systemStudies.filter((system) => system.category === activeCategory),
    [activeCategory],
  );

  return (
    <section
      aria-labelledby="systems-title"
      className="systems-section"
      id="systems"
    >
      <div className="section-rail section-rail--systems">
        <h2 className="section-index" id="systems-title">
          02 // SELECTED SYSTEMS
        </h2>
        <span className="systems-count">04 CASE STUDIES / 2025—26</span>
      </div>

      <div className="systems-intro">
        <div>
          <p className="systems-overline">SELECTED SYSTEMS &amp; ARCHITECTURE</p>
          <h3>Built with a point of view.</h3>
        </div>
        <p>
          Four explorations in routing, interface architecture, retrieval, and
          real-time collaboration.
        </p>
      </div>

      <div aria-label="Filter systems by discipline" className="system-filters">
        {categories.map((category) => (
          <button
            aria-pressed={activeCategory === category}
            className="system-filter"
            key={category}
            onClick={() => setActiveCategory(category)}
            type="button"
          >
            {category === "ALL" ? "ALL" : category.toUpperCase()}
          </button>
        ))}
      </div>

      <div className="systems-grid">
        {visibleSystems.map((system) => (
          <button
            aria-label={`Inspect specification for ${system.name}`}
            className="system-card"
            key={system.id}
            onClick={() => setSelectedSystem(system)}
            type="button"
          >
            <Crosshairs corners={["top-left", "top-right"]} />
            <div className="system-card__topline">
              <span className="system-card__index">{system.id}</span>
              <span className="system-card__category">
                {system.category} / {system.year}
              </span>
              <span className="system-card__inspect">INSPECT SPEC ↗</span>
            </div>
            <div className="system-card__diagram">
              <BlueprintDiagram
                title={`${system.name} blueprint`}
                type={system.diagramType}
              />
              <span className="system-card__diagram-label">
                FIG. {system.id.slice(-2)} / SCHEMATIC
              </span>
            </div>
            <div className="system-card__copy">
              <h3>{system.name}</h3>
              <p>{system.summary}</p>
            </div>
            <div className="system-metrics">
              {system.metrics.map((metric) => (
                <span className="system-metric" key={metric.label}>
                  <strong>{metric.value}</strong>
                  <small>{metric.label}</small>
                </span>
              ))}
            </div>
          </button>
        ))}
        {activeCategory !== "ALL" && visibleSystems.length === 0 && (
          <p className="systems-empty">NO SYSTEMS IN THIS DISCIPLINE.</p>
        )}
        <Crosshairs accent placement="center" />
      </div>

      <SpecDrawer
        onClose={() => setSelectedSystem(null)}
        system={selectedSystem}
      />
    </section>
  );
}
