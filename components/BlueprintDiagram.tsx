import type { DiagramType } from "@/lib/data";

interface BlueprintDiagramProps {
  type: DiagramType;
  title?: string;
}

const gridX = [40, 80, 120, 160, 200, 240, 280, 320, 360] as const;
const gridY = [40, 80, 120, 160, 200, 240] as const;

function DiagramGrid() {
  return (
    <g className="diagram-grid">
      {gridX.map((x) => (
        <path d={`M ${x} 24 V 246`} key={`x-${x}`} />
      ))}
      {gridY.map((y) => (
        <path d={`M 24 ${y} H 376`} key={`y-${y}`} />
      ))}
    </g>
  );
}

function RoutingGraph() {
  return (
    <>
      <path className="diagram-line" d="M66 135H130" />
      <path className="diagram-line diagram-line--active" d="M166 135H216V70H280" />
      <path className="diagram-line" d="M216 135H280" />
      <path className="diagram-line" d="M216 135V200H280" />
      <rect className="diagram-node" x="30" y="118" width="36" height="34" />
      <rect className="diagram-node diagram-node--active" x="130" y="118" width="36" height="34" />
      <rect className="diagram-node" x="280" y="54" width="70" height="32" />
      <rect className="diagram-node" x="280" y="119" width="70" height="32" />
      <rect className="diagram-node" x="280" y="184" width="70" height="32" />
      <text x="30" y="105">INGRESS</text>
      <text x="124" y="105">CLASSIFIER</text>
      <text x="286" y="75">MODEL A</text>
      <text x="286" y="140">MODEL B</text>
      <text x="286" y="205">MODEL C</text>
      <circle className="diagram-signal" cx="238" cy="70" r="4" />
      <path className="diagram-dimension" d="M30 232H350" />
      <text x="30" y="248">ROUTE GRAPH / 01</text>
    </>
  );
}

function GridBlueprint() {
  return (
    <>
      <rect className="diagram-frame" x="40" y="38" width="300" height="186" />
      <path className="diagram-line diagram-line--active" d="M224 38V224M40 150H340" />
      <path className="diagram-line" d="M100 38V224M160 38V224M280 38V224M40 76H340M40 188H340" />
      <path className="diagram-dimension" d="M40 26H340M28 38V224" />
      <path className="diagram-tick" d="M40 22V30M340 22V30M24 38H32M24 224H32" />
      <rect className="diagram-fill-blue" x="224" y="150" width="116" height="74" />
      <text x="49" y="56">12-COLUMN FIELD</text>
      <text x="235" y="176">PRIMARY</text>
      <text x="235" y="190">CONTENT CELL</text>
      <text x="42" y="246">GRID / 12 × 6 MODULES</text>
      <text x="168" y="32">1 : 1.618</text>
    </>
  );
}

function IndexMatrix() {
  const cells = Array.from({ length: 42 }, (_, index) => {
    const column = index % 7;
    const row = Math.floor(index / 7);
    const highlighted = [9, 10, 17, 24, 31, 32, 38].includes(index);
    return (
      <rect
        className={highlighted ? "diagram-fill-blue" : "diagram-cell"}
        height="21"
        key={index}
        width="30"
        x={48 + column * 36}
        y={55 + row * 27}
      />
    );
  });

  return (
    <>
      <path className="diagram-line" d="M48 224H336M48 224V48" />
      <path className="diagram-dimension" d="M48 40V34H336V40M40 55H34V217H40" />
      {cells}
      <path className="diagram-line diagram-line--active" d="M63 198L99 171L135 171L171 144L207 144L243 117L279 117" />
      <circle className="diagram-signal" cx="279" cy="117" r="4" />
      <text x="48" y="246">LEXICAL → VECTOR → RRF</text>
      <text x="292" y="236">QUERY</text>
      <text transform="rotate(-90 20 130)" x="20" y="130">CHUNKS</text>
    </>
  );
}

function TopologyNodes() {
  return (
    <>
      <path className="diagram-line" d="M64 74H124V132H190V74H264" />
      <path className="diagram-line diagram-line--active" d="M64 196H124V132H190V196H264" />
      <path className="diagram-line" d="M190 74V132H324V196" />
      <path className="diagram-line" d="M264 74V196" />
      <rect className="diagram-node" x="48" y="58" width="32" height="32" />
      <rect className="diagram-node diagram-node--active" x="108" y="116" width="32" height="32" />
      <rect className="diagram-node" x="174" y="58" width="32" height="32" />
      <rect className="diagram-node" x="174" y="180" width="32" height="32" />
      <rect className="diagram-node" x="248" y="58" width="32" height="32" />
      <rect className="diagram-node" x="248" y="180" width="32" height="32" />
      <rect className="diagram-node" x="308" y="180" width="32" height="32" />
      <circle className="diagram-signal" cx="190" cy="132" r="4" />
      <text x="48" y="42">CLIENT</text>
      <text x="174" y="42">STATE</text>
      <text x="248" y="42">NODES</text>
      <text x="280" y="236">SYNC / ORTHOGONAL FLOW</text>
    </>
  );
}

function HeroSchematic() {
  return (
    <>
      <path className="diagram-grid" d="M40 28V242M80 28V242M120 28V242M160 28V242M200 28V242M240 28V242M280 28V242M320 28V242M360 28V242M28 40H372M28 80H372M28 120H372M28 160H372M28 200H372M28 240H372" />
      <rect className="diagram-frame" x="70" y="48" width="260" height="174" />
      <rect className="diagram-frame diagram-frame--inner" x="104" y="72" width="192" height="126" />
      <path className="diagram-construction" d="M70 48L330 222M330 48L70 222M200 28V242M28 135H372" />
      <path className="diagram-line diagram-line--active" d="M200 72V198M104 135H296" />
      <rect className="diagram-fill-blue" x="186" y="121" width="28" height="28" />
      <path className="diagram-dimension" d="M70 34H330M56 48V222" />
      <path className="diagram-tick" d="M70 30V38M330 30V38M52 48H60M52 222H60" />
      <text x="73" y="28">N / 17.44°</text>
      <text x="274" y="242">E / 78.34°</text>
      <text x="114" y="92">SYSTEM FIELD 01</text>
      <text x="222" y="128">ORIGIN</text>
    </>
  );
}

export default function BlueprintDiagram({
  type,
  title = "Architectural system diagram",
}: BlueprintDiagramProps) {
  return (
    <svg
      aria-label={title}
      className={`blueprint-svg blueprint-svg--${type}`}
      preserveAspectRatio="xMidYMid meet"
      role="img"
      viewBox="0 0 400 270"
    >
      <rect className="diagram-canvas" height="270" width="400" />
      {type === "hero-schematic" ? (
        <HeroSchematic />
      ) : (
        <>
          <DiagramGrid />
          {type === "routing-graph" && <RoutingGraph />}
          {type === "grid-blueprint" && <GridBlueprint />}
          {type === "index-matrix" && <IndexMatrix />}
          {type === "topology-nodes" && <TopologyNodes />}
        </>
      )}
    </svg>
  );
}
