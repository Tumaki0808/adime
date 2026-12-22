"use client";

const columns = Array.from({ length: 12 }, (_, index) => index);

export default function GridOverlay() {
  return (
    <div aria-hidden="true" className="grid-overlay">
      {columns.map((column) => (
        <span className="grid-overlay__column" key={column} />
      ))}
    </div>
  );
}
