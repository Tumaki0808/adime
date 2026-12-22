import Crosshairs from "@/components/Crosshairs";
import { architecturePillars } from "@/lib/data";

function PillarMark({ name }: { name: string }) {
  if (name === "systems") {
    return (
      <svg aria-hidden="true" className="pillar-mark" viewBox="0 0 32 32">
        <path d="M4.5 8.5h8v8h-8zM19.5 8.5h8v8h-8zM12 12.5h7.5M8.5 16.5v7h15v-7" />
        <path d="M16 20v7" />
      </svg>
    );
  }

  if (name === "interfaces") {
    return (
      <svg aria-hidden="true" className="pillar-mark" viewBox="0 0 32 32">
        <path d="M4.5 5.5h23v21h-23zM4.5 11h23M11 11v15.5M19 11v15.5" />
        <path d="M7.5 8.25h1M11.5 8.25h1" />
      </svg>
    );
  }

  return (
    <svg aria-hidden="true" className="pillar-mark" viewBox="0 0 32 32">
      <path d="M16 4.5 27.5 11v10L16 27.5 4.5 21V11z" />
      <path d="M16 4.5v9M4.5 11l11.5 6.5L27.5 11M16 17.5v10" />
      <circle cx="16" cy="17.5" r="2" />
    </svg>
  );
}

export default function ArchitectureSection() {
  return (
    <section
      aria-labelledby="architecture-title"
      className="architecture-section"
      id="architecture"
    >
      <div className="section-rail">
        <h2 className="section-index" id="architecture-title">
          01 // ARCHITECTURE
        </h2>
        <p>HOW SYSTEMS ARE BUILT</p>
      </div>

      <div className="architecture-grid">
        {architecturePillars.map((pillar) => (
          <article className="architecture-cell" key={pillar.index}>
            <Crosshairs
              corners={["top-left", "top-right", "bottom-left", "bottom-right"]}
            />
            <div className="architecture-cell__head">
              <span className="architecture-number">{pillar.index}</span>
              <PillarMark name={pillar.icon} />
            </div>
            <h3>{pillar.title}</h3>
            <p className="architecture-description">{pillar.description}</p>
            <div className="architecture-spec">
              <span aria-hidden="true" />
              {pillar.specification}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
