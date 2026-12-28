// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { newGame } from "../game/game.ts";
import { BAYS, LABEL_DEPTH, shownIn } from "./bays.ts";

type Box = [number, number, number, number];
const overlap = (a: Box, b: Box) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
const labelBox = ([x, y, width]: [number, number, number]): Box => [
  x - width / 2,
  y - LABEL_DEPTH / 2,
  x + width / 2,
  y + LABEL_DEPTH / 2
];

describe("the warehouse bays", () => {
  it("has one bay for each item the shop holds", () => {
    const items = newGame(36)
      .scenario.items.map((item) => item.id)
      .sort();
    expect(BAYS.map((bay) => bay.itemId).sort()).toEqual(items);
  });

  it("shows nothing in an empty bay, and never more than the bay has room for", () => {
    const bikes = BAYS.find((bay) => bay.itemId === "city-bike")!;
    expect(shownIn(bikes, 0)).toBe(0);
    expect(shownIn(bikes, 3)).toBe(3);
    expect(shownIn(bikes, 40)).toBe(bikes.slots.length);
  });

  it("keeps a part bay to one cart however many parts there are", () => {
    const wheels = BAYS.find((bay) => bay.itemId === "wheel")!;
    expect(shownIn(wheels, 1)).toBe(1);
    expect(shownIn(wheels, 26)).toBe(1);
  });

  it("stands every unit inside its own bay's outline", () => {
    for (const bay of BAYS) {
      for (const [x, y] of bay.slots) {
        expect(x).toBeGreaterThan(bay.area[0]);
        expect(x).toBeLessThan(bay.area[2]);
        expect(y).toBeGreaterThan(bay.area[1]);
        expect(y).toBeLessThan(bay.area[3]);
      }
    }
  });

  it("paints no bay or quantity over another", () => {
    const boxes = BAYS.flatMap((bay) => [bay.area, labelBox(bay.label)]);
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) expect(overlap(boxes[i]!, boxes[j]!), `${i} over ${j}`).toBe(false);
    }
  });
});
