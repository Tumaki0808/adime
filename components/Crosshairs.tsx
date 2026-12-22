export type CrosshairCorner =
  | "top-left"
  | "top-right"
  | "bottom-left"
  | "bottom-right"
  | "center";

interface CrosshairsProps {
  corners?: readonly CrosshairCorner[];
  accent?: boolean;
  placement?: "corners" | "center";
}

const allCorners: readonly CrosshairCorner[] = [
  "top-left",
  "top-right",
  "bottom-left",
  "bottom-right",
];

export default function Crosshairs({
  corners = allCorners,
  accent = false,
  placement = "corners",
}: CrosshairsProps) {
  const marks = placement === "center" ? (["center"] as const) : corners;

  return (
    <>
      {marks.map((corner) => (
        <span
          aria-hidden="true"
          className={`crosshair crosshair--${corner}${accent ? " crosshair--accent" : ""}`}
          key={corner}
        >
          <span className="crosshair__horizontal" />
          <span className="crosshair__vertical" />
        </span>
      ))}
    </>
  );
}
