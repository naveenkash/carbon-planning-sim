// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { WAITING, WAITING_SECOND, waitingSpot } from "./queues.ts";

/** The floor a waiting cart or bike takes: a cart is 1.53 x 0.86 m, the longest bike 2.57 x 0.66 m from 0.89 m behind its middle. */
const SIZES = { cart: { back: 0.77, front: 0.77, half: 0.43 }, bike: { back: 0.89, front: 1.68, half: 0.33 } };

function box(spot: readonly [number, number, number], size: { back: number; front: number; half: number }) {
  const [x, y, facing] = spot;
  const along = Math.abs(Math.cos(facing)) > 0.5;
  const sign = along ? Math.sign(Math.cos(facing)) : Math.sign(Math.sin(facing));
  const [a0, a1] = sign > 0 ? [-size.back, size.front] : [-size.front, size.back];
  return along ? [x + a0, y - size.half, x + a1, y + size.half] : [x - size.half, y + a0, x + size.half, y + a1];
}

const apart = (a: number[], b: number[]) => a[2]! <= b[0]! || b[2]! <= a[0]! || a[3]! <= b[1]! || b[3]! <= a[1]!;

describe("where work waits at a station", () => {
  it("gives every waiting cart or bike floor of its own", () => {
    const all = Object.entries(WAITING).flatMap(([station, spots]) =>
      spots.map((spot, i) => ({
        name: `${station} ${i + 1}`,
        box: box(spot, station === "bench" ? SIZES.bike : SIZES.cart)
      }))
    );
    for (let i = 0; i < all.length; i++)
      for (let j = i + 1; j < all.length; j++)
        expect(apart(all[i]!.box, all[j]!.box), `${all[i]!.name} and ${all[j]!.name}`).toBe(true);
  });

  it("keeps a second machine's waiting work clear of the bench's", () => {
    const bench = WAITING.bench!.map((spot) => box(spot, SIZES.bike));
    for (const [station, spots] of Object.entries(WAITING_SECOND)) {
      const boxes = spots.map((spot) => box(spot, station === "bench" ? SIZES.bike : SIZES.cart));
      for (const [i, a] of boxes.entries()) {
        for (const b of bench) expect(apart(a, b), `${station}-2 ${i + 1} and the bench`).toBe(true);
        for (const b of boxes.slice(i + 1)) expect(apart(a, b), `${station}-2 ${i + 1}`).toBe(true);
      }
    }
    expect(waitingSpot("saw-2", 1)).toEqual(WAITING_SECOND.saw![0]);
    expect(waitingSpot("paint-2", 1)).toBeNull();
  });

  it("has no spot for the job at the station, nor past the last one", () => {
    expect(waitingSpot("saw", 0)).toBeNull();
    expect(waitingSpot("saw", 1)).toEqual(WAITING.saw![0]);
    expect(waitingSpot("saw", WAITING.saw!.length + 1)).toBeNull();
    expect(waitingSpot("nowhere", 1)).toBeNull();
  });
});
