// SPDX-License-Identifier: AGPL-3.0-only
// A side view of the bike, drawn so each part of its bill of material can be
// told apart: frame, wheels and, on the cargo bike, the box.

const FRAME = "#e2530a";
const WHEEL = "#15171c";
const BOX = "#2f6fde";

function Wheel({ x }: { x: number }) {
  const spokes = Array.from({ length: 12 }, (_, i) => (i * Math.PI) / 6);
  return (
    <g>
      <circle cx={x} cy={150} r={46} fill="none" stroke={WHEEL} strokeWidth={6} />
      <circle cx={x} cy={150} r={40} fill="none" stroke={WHEEL} strokeWidth={1} opacity={0.45} />
      {spokes.map((angle) => (
        <line
          key={angle}
          x1={x}
          y1={150}
          x2={x + Math.cos(angle) * 40}
          y2={150 + Math.sin(angle) * 40}
          stroke={WHEEL}
          strokeWidth={0.8}
          opacity={0.5}
        />
      ))}
      <circle cx={x} cy={150} r={5} fill={WHEEL} />
    </g>
  );
}

/** The city bike, or the cargo bike with its box between the bars and the front wheel. */
export function BikeDrawing({ cargo }: { cargo: boolean }) {
  // The cargo bike is a long-john: the front wheel sits ahead of the box.
  const front = cargo ? 318 : 250;
  const head = cargo ? 196 : 222;
  const legend = [
    { color: FRAME, label: "Frame" },
    { color: WHEEL, label: "2 Wheels" },
    ...(cargo ? [{ color: BOX, label: "Cargo box" }] : [])
  ];
  return (
    <figure className="bike">
      <svg
        viewBox={`0 0 ${cargo ? 380 : 312} 210`}
        role="img"
        aria-label={cargo ? "A cargo bike seen from the side" : "A city bike seen from the side"}
      >
        <line x1={8} y1={198} x2={cargo ? 372 : 304} y2={198} stroke={WHEEL} strokeWidth={1} opacity={0.25} />
        <Wheel x={62} />
        <Wheel x={front} />
        <g fill="none" stroke={FRAME} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round">
          {/* rear triangle, seat tube, top tube and down tube */}
          <path d={`M62 150 L132 150 L112 72 Z`} />
          <path d={`M112 72 L${head} 64 L132 150`} />
          {/* head tube and fork, or the long boom that carries the box */}
          <path d={`M${head} 52 L${head + 6} 84`} />
          {cargo ? (
            <path d={`M132 150 L296 150 L${front} 150 M${head + 6} 84 L210 150`} />
          ) : (
            <path d={`M${head + 6} 84 L${front} 150`} />
          )}
        </g>
        {cargo && (
          <g>
            <path
              d="M214 96 L300 96 L292 146 L222 146 Z"
              fill={BOX}
              opacity={0.16}
              stroke={BOX}
              strokeWidth={4}
              strokeLinejoin="round"
            />
            <line x1={218} y1={112} x2={297} y2={112} stroke={BOX} strokeWidth={1.5} opacity={0.6} />
          </g>
        )}
        <g fill="none" stroke={WHEEL} strokeWidth={5} strokeLinecap="round">
          {/* saddle, bars, crank */}
          <path d="M96 60 L126 60" />
          <path d="M112 72 L110 62" strokeWidth={4} />
          <path d={`M${head} 52 L${head - 4} 38 L${head + 16} 34`} strokeWidth={4} />
          <circle cx={132} cy={150} r={11} strokeWidth={3} />
          <path d="M132 150 L146 168" strokeWidth={3} />
        </g>
      </svg>
      <figcaption>
        {legend.map((entry) => (
          <span key={entry.label}>
            <i style={{ background: entry.color }} />
            {entry.label}
          </span>
        ))}
      </figcaption>
    </figure>
  );
}
