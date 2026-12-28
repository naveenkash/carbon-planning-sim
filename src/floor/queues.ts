// SPDX-License-Identifier: AGPL-3.0-only
// Where work waits its turn at a station, in floor metres. Each spot is open floor: clear of the
// station, its people, the walkway, the lanes carts and the forklift use, and every other spot.
// The first spot is taken by whoever is next. Work that has no spot left waits out of sight, in the stores.

const QUARTER = Math.PI / 2;

/** x, y and the way the cart or bike faces while it waits. */
export type WaitingSpot = [number, number, number];

export const WAITING: Record<string, WaitingSpot[]> = {
  // Two short rows between the station and the walkway, beside the way in.
  saw: [
    [-3.2, 2.1, 0],
    [-3.2, 0.95, 0],
    [-1.45, 2.1, 0],
    [-1.45, 0.95, 0]
  ],
  welder: [
    [3.25, 2.05, 0],
    [3.25, 0.9, 0],
    [4.85, 2.05, 0],
    [4.85, 0.9, 0]
  ],
  // West of the booth, short of the receiving door's lane.
  paint: [
    [-8.9, -7.6, 0],
    [-8.9, -6.5, 0],
    [-10.6, -6.5, 0]
  ],
  // The first bike parks nose to the bench, east of the lane the forklift drives down; the next stands by the south wall.
  bench: [
    [6.7, -4.95, QUARTER],
    [6.6, -8.0, 0]
  ]
};

/**
 * Where work waits for a second machine, which stands in the spare bay: by the wall south of it, past the bench's own.
 * A second paint booth's own lane runs there, so its work waits out of sight.
 */
export const WAITING_SECOND: Record<string, WaitingSpot[]> = {
  saw: [[9.3, -7.85, 0]],
  welder: [[9.3, -7.85, 0]],
  paint: [],
  // a long bike would not fit beside the first bench's
  bench: []
};

/** The id of a station's second machine ends in this. */
const SECOND = "-2";

/**
 * Where the cart that is `wait` places from the station stands: 0 is at the station itself, so it has
 * no waiting spot. Null means there is no room left on the floor for it.
 */
export function waitingSpot(station: string, wait: number): WaitingSpot | null {
  if (wait <= 0) return null;
  const spots = station.endsWith(SECOND) ? WAITING_SECOND[station.slice(0, -SECOND.length)] : WAITING[station];
  return spots?.[wait - 1] ?? null;
}
