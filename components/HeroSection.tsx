"use client";

import { ArrowDown, ArrowUpRight } from "lucide-react";
import { useState, type PointerEvent } from "react";
import BlueprintDiagram from "@/components/BlueprintDiagram";
import Crosshairs from "@/components/Crosshairs";
import LiveClock from "@/components/LiveClock";
import { identity } from "@/lib/data";

interface Coordinates {
  x: number;
  y: number;
}

export default function HeroSection() {
  const [coordinates, setCoordinates] = useState<Coordinates>({
    x: 0,
    y: 0,
  });

  function updateCoordinates(event: PointerEvent<HTMLDivElement>) {
    if (event.pointerType === "touch") return;
    const bounds = event.currentTarget.getBoundingClientRect();
    const x = Math.round(((event.clientX - bounds.left) / bounds.width) * 999);
    const y = Math.round(((event.clientY - bounds.top) / bounds.height) * 999);
    setCoordinates({
      x: Math.max(0, Math.min(999, x)),
      y: Math.max(0, Math.min(999, y)),
    });
  }

  return (
    <section aria-labelledby="hero-title" className="hero-monolith" id="index">
      <div className="hero-meta-grid">
        <div className="hero-meta-cell">
          <span>INDEX //</span> 00
        </div>
        <div className="hero-meta-cell">
          <span>ENTITY //</span> ADITYA GIRI
        </div>
        <div className="hero-meta-cell">
          <span>LOC //</span> HYD, IN <LiveClock />
        </div>
        <div className="hero-meta-cell hero-meta-cell--status">
          <span>STATUS //</span>
          <i aria-hidden="true" />
          BUILDING SYSTEMS
        </div>
      </div>

      <div className="hero-main-grid">
        <div className="hero-copy-cell">
          <Crosshairs corners={["top-left", "bottom-right"]} />
          <p className="hero-kicker">{identity.positioning}</p>
          <h1 className="hero-title" id="hero-title">
            <span>ARCHITECTING</span>
            <span>FAST SYSTEMS &amp;</span>
            <span className="hero-title-accent">SHARP INTERFACES.</span>
          </h1>
          <p className="hero-thesis">
            Engineering reliable systems with the clarity of good architecture.
            From low-latency AI infrastructure to precise, high-density interfaces.
          </p>
          <div className="hero-actions">
            <a className="button-primary" href="#systems">
              EXPLORE SYSTEMS <ArrowDown aria-hidden="true" size={14} />
            </a>
            <a
              className="button-outline"
              href={identity.linkedIn}
              rel="noreferrer"
              target="_blank"
            >
              CONNECT ON LINKEDIN <ArrowUpRight aria-hidden="true" size={14} />
            </a>
          </div>
        </div>

        <div className="hero-blueprint-cell">
          <div
            aria-label="Interactive architectural schematic"
            className="hero-blueprint"
            onPointerMove={updateCoordinates}
            role="img"
          >
            <div className="blueprint-label blueprint-label--top">
              FIG. 00 / SYSTEM FIELD
            </div>
            <BlueprintDiagram
              title="Architectural site schematic"
              type="hero-schematic"
            />
            <Crosshairs
              accent
              corners={["top-left", "top-right", "bottom-left", "bottom-right"]}
            />
            <div className="blueprint-coordinate">
              <span>LOCAL COORDINATE</span>
              <span>
                X: {String(coordinates.x).padStart(3, "0")} / Y:{" "}
                {String(coordinates.y).padStart(3, "0")}
              </span>
            </div>
            <span aria-hidden="true" className="blueprint-axis blueprint-axis--x">
              X
            </span>
            <span aria-hidden="true" className="blueprint-axis blueprint-axis--y">
              Y
            </span>
          </div>
          <p className="hero-coordinate-note">
            <span>{identity.coordinates}</span>
            <span>HYDERABAD / INDIA</span>
          </p>
        </div>
      </div>

      <a className="hero-scroll" href="#architecture">
        <span>SCROLL TO EXPLORE</span>
        <span aria-hidden="true">↓</span>
      </a>
    </section>
  );
}
