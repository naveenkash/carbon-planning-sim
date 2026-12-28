// SPDX-License-Identifier: AGPL-3.0-only
// The few line icons the game uses, drawn on a 16-unit grid with one stroke weight.
import type { ReactNode } from "react";

const icon = (body: ReactNode) =>
  function Icon() {
    return (
      <svg
        viewBox="0 0 16 16"
        width="16"
        height="16"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        {body}
      </svg>
    );
  };

export const IconHome = icon(<path d="M2.5 7.5 8 3l5.5 4.5V13h-3.6V9.6H6.1V13H2.5z" />);
export const IconPanels = icon(
  <>
    <rect x="2" y="3" width="12" height="10" rx="2" />
    <path d="M6 3v10M10 3v10" />
  </>
);
export const IconBack = icon(
  <path d="M6.5 4 3 7.5 6.5 11M3 7.5h6.5a3.5 3.5 0 0 1 0 7H8" transform="translate(0 -1.5)" />
);
export const IconForward = icon(
  <path d="M9.5 4 13 7.5 9.5 11M13 7.5H6.5a3.5 3.5 0 0 0 0 7H8" transform="translate(0 -1.5)" />
);
export const IconFold = icon(<path d="m4 6 4 4 4-4" strokeWidth="1.8" />);
export const IconPlay = icon(<path d="M5 3.5v9l7-4.5z" fill="currentColor" />);
export const IconPause = icon(<path d="M5.5 3.5v9M10.5 3.5v9" strokeWidth="2.2" />);
export const IconGrip = icon(
  <g fill="currentColor" stroke="none">
    {[4, 8, 12].flatMap((y) => [6, 10].map((x) => <circle key={`${x}:${y}`} cx={x} cy={y} r="1.1" />))}
  </g>
);
export const IconPlus = icon(<path d="M8 3.5v9M3.5 8h9" />);
export const IconCheck = icon(<path d="m3.5 8.5 3 3 6-7" strokeWidth="2" />);
export const IconAlert = icon(<path d="M8 3.5v5.5M8 12v.2" strokeWidth="2.2" />);
export const IconDot = icon(<circle cx="8" cy="8" r="2" fill="currentColor" stroke="none" />);
