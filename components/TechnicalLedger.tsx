import { specifications } from "@/lib/data";

export default function TechnicalLedger() {
  return (
    <section aria-labelledby="stack-title" className="ledger-section" id="stack">
      <div className="section-rail">
        <h2 className="section-index" id="stack-title">
          04 // TECHNICAL LEDGER
        </h2>
        <p>MATERIAL SCHEDULE / 04 DISCIPLINES</p>
      </div>

      <div aria-label="Technical specifications" className="spec-table" role="table">
        <div role="rowgroup">
          <div className="spec-table__head" role="row">
            <span role="columnheader">REFERENCE</span>
            <span role="columnheader">DISCIPLINE</span>
            <span role="columnheader">MATERIALS</span>
            <span role="columnheader">FOCUS</span>
          </div>
        </div>
        <div role="rowgroup">
          {specifications.map((specification) => (
            <div className="spec-row" key={specification.index} role="row">
              <span className="spec-row__index" role="cell">
                {specification.index}
              </span>
              <span className="spec-row__discipline" role="cell">
                {specification.discipline}
              </span>
              <span className="spec-row__materials" role="cell">
                {specification.materials}
              </span>
              <span className="spec-row__focus" role="cell">
                {specification.focus}
              </span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
