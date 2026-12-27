export const identity = {
  name: "Aditya Giri",
  domain: "https://adityagiri.me",
  displayDomain: "adityagiri.me",
  linkedIn: "https://www.linkedin.com/in/aditya-giri-544975300",
  github: "https://github.com/Tumaki0808",
  positioning:
    "Computer Science Undergraduate (IIIT Hyderabad) · Systems, Interfaces & AI Architecture",
  location: "Hyderabad, India",
  coordinates: "17.44° N, 78.34° E",
} as const;

export type WorkCategory =
  | "AI Infra"
  | "Design Systems"
  | "Retrieval"
  | "Real-Time";

export type DiagramType =
  | "routing-graph"
  | "grid-blueprint"
  | "index-matrix"
  | "topology-nodes"
  | "hero-schematic";

export interface SystemMetric {
  value: string;
  label: string;
}

export interface SystemStudy {
  id: string;
  name: string;
  category: WorkCategory;
  year: string;
  summary: string;
  problem: string;
  architectureNotes: readonly string[];
  deliverables: readonly string[];
  metrics: readonly SystemMetric[];
  stack: readonly string[];
  diagramType: DiagramType;
}

export const systemStudies: readonly SystemStudy[] = [
  {
    id: "SYS.01",
    name: "AETHER ROUTER",
    category: "AI Infra",
    year: "2026",
    summary:
      "Deterministic multi-model LLM routing with semantic caching, fallback graphs, and explicit token budgets.",
    problem:
      "Model selection is often a collection of opaque heuristics. Aether treats routing as an observable system: requests are classified, budgeted, and sent through a predictable fallback graph.",
    architectureNotes: [
      "A compact classifier selects a route using request intent, latency targets, and per-model budgets.",
      "Semantic cache checks happen before provider calls, with bounded lookup work and a 38ms p95 overhead target.",
      "Fallback edges are explicit and auditable; route outcomes feed reliability and cost instrumentation.",
    ],
    deliverables: [
      "Typed routing policy and model capability registry",
      "Semantic-cache and token-budget interfaces",
      "Fallback graph with per-edge observability",
    ],
    metrics: [
      { value: "38ms", label: "P95 OVERHEAD" },
      { value: "99.94%", label: "ROUTE RELIABILITY" },
      { value: "4.2×", label: "COST REDUCTION" },
    ],
    stack: ["TypeScript", "Next.js", "Edge Runtime", "Redis"],
    diagramType: "routing-graph",
  },
  {
    id: "SYS.02",
    name: "MONOLITH GRID",
    category: "Design Systems",
    year: "2026",
    summary:
      "A zero-runtime Swiss-grid layout engine for dense developer consoles and financial terminals.",
    problem:
      "High-density interfaces need precise alignment without adding runtime weight. Monolith Grid defines a strict layout vocabulary for information-rich screens that remains responsive and legible.",
    architectureNotes: [
      "Composable grid primitives share a spacing scale and named structural tracks.",
      "Layout decisions compile to CSS Grid and native browser behavior—no runtime layout engine.",
      "Contrast, keyboard order, and density are treated as first-class system constraints.",
    ],
    deliverables: [
      "Grid and spacing token specification",
      "Responsive console layout patterns",
      "Accessible dense-table interaction states",
    ],
    metrics: [
      { value: "0KB", label: "RUNTIME CSS" },
      { value: "60fps", label: "DENSE TABLES" },
      { value: "WCAG AAA", label: "CONTRAST" },
    ],
    stack: ["React", "CSS Grid", "Tailwind", "AST Tooling"],
    diagramType: "grid-blueprint",
  },
  {
    id: "SYS.03",
    name: "KINETIC INDEX",
    category: "Retrieval",
    year: "2025",
    summary:
      "Hybrid vector and BM25 code search for local monorepos with incremental AST chunking.",
    problem:
      "Repository search loses context when it treats source code as plain text. Kinetic Index combines lexical and vector signals while preserving syntax-aware chunks and local-first workflows.",
    architectureNotes: [
      "Incremental AST chunking updates only changed symbols and their dependent fragments.",
      "BM25 and vector candidates are fused with reciprocal-rank fusion for stable relevance.",
      "A local index keeps source data close and makes query latency predictable.",
    ],
    deliverables: [
      "Incremental source indexer and AST chunk model",
      "Hybrid candidate retrieval and RRF ranker",
      "Local query interface with latency instrumentation",
    ],
    metrics: [
      { value: "12ms", label: "QUERY LATENCY" },
      { value: "100K+", label: "LOC INDEXED" },
      { value: "RRF", label: "HYBRID RANKING" },
    ],
    stack: ["Python", "Rust", "SQLite-vec", "TypeScript"],
    diagramType: "index-matrix",
  },
  {
    id: "SYS.04",
    name: "SIGNAL CANVAS",
    category: "Real-Time",
    year: "2025",
    summary:
      "A multiplayer spatial workspace for mapping system topologies with CRDT synchronization.",
    problem:
      "Distributed architecture diagrams become stale when collaboration is bolted on later. Signal Canvas models edits as shared spatial state, with a keyboard-first interface and deterministic conflict handling.",
    architectureNotes: [
      "CRDT-backed document operations converge without locking the shared canvas.",
      "Orthogonal topology edges and node state are stored independently from viewport controls.",
      "Keyboard commands expose creation, selection, and navigation without pointer-only paths.",
    ],
    deliverables: [
      "Shared topology document and synchronization model",
      "Spatial canvas interaction and keyboard command map",
      "WebSocket event contract and persistence boundaries",
    ],
    metrics: [
      { value: "<18ms", label: "SYNC DELTA" },
      { value: "CRDT", label: "CONFLICT-FREE" },
      { value: "100%", label: "KEYBOARD NAV" },
    ],
    stack: ["Next.js", "WebSockets", "Canvas 2D", "PostgreSQL"],
    diagramType: "topology-nodes",
  },
];

export const architecturePillars = [
  {
    index: "01",
    title: "DETERMINISTIC SYSTEMS",
    description:
      "Clean abstractions, strict types, and predictable failure modes make complex systems easier to trust.",
    specification: "LATENCY < 50MS",
    icon: "systems",
  },
  {
    index: "02",
    title: "STRUCTURAL INTERFACES",
    description:
      "Typography, grid tension, and tactile speed bring dense information into focus without visual noise.",
    specification: "ZERO-SLOP UI",
    icon: "interfaces",
  },
  {
    index: "03",
    title: "APPLIED AI ENGINEERING",
    description:
      "Practical LLM tooling, low-latency retrieval, and measurable utility over novelty for its own sake.",
    specification: "PRODUCTION-FIRST",
    icon: "intelligence",
  },
] as const;

export const specifications = [
  {
    index: "SPEC.01",
    discipline: "LANGUAGES",
    materials: "TypeScript / Python / C++ / SQL",
    focus: "Precise models & algorithms",
  },
  {
    index: "SPEC.02",
    discipline: "FRONTEND & UI",
    materials: "Next.js / React / Tailwind / CSS Grid",
    focus: "High-signal interfaces",
  },
  {
    index: "SPEC.03",
    discipline: "BACKEND & SYSTEMS",
    materials: "Node.js / PostgreSQL / Redis / Edge",
    focus: "Reliable, low-latency services",
  },
  {
    index: "SPEC.04",
    discipline: "AI & INFRASTRUCTURE",
    materials: "LLM Tooling / RAG / Vercel / Docker",
    focus: "Useful applied intelligence",
  },
] as const;

export const sectionLinks = [
  { index: "01", label: "INDEX", href: "#index" },
  { index: "02", label: "ARCHITECTURE", href: "#architecture" },
  { index: "03", label: "SYSTEMS", href: "#systems" },
  { index: "04", label: "STACK", href: "#stack" },
  { index: "05", label: "CONTACT", href: "#contact" },
  { index: "06", label: "PHIL", href: "/phil" },
] as const;
