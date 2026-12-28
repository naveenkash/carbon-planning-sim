// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { advanceWeek, newGameIn, releaseAllDue } from "./game.ts";
import { startingScenario } from "./world.ts";
import { randomWorld } from "./worlds.ts";

describe("randomWorld", () => {
  it("is the usual workshop when nothing may stray", () => {
    expect(randomWorld(7, 0)).toEqual(startingScenario());
  });

  it("draws the same workshop from the same seed, and another from another", () => {
    expect(randomWorld(7)).toEqual(randomWorld(7));
    expect(randomWorld(7)).not.toEqual(randomWorld(8));
  });

  it("keeps every bill pointing at an item that exists, with at least one of it", () => {
    for (let seed = 1; seed <= 40; seed++) {
      const world = randomWorld(seed);
      const ids = new Set(world.items.map((item) => item.id));
      for (const item of world.items) {
        for (const line of item.bom) {
          expect(ids.has(line.itemId)).toBe(true);
          expect(line.quantity).toBeGreaterThanOrEqual(1);
        }
        for (const step of item.routing) expect(step.laborTime).toBeGreaterThan(0);
        expect(item.onHand).toBeGreaterThanOrEqual(0);
      }
    }
  });

  it("deals the same orders as the usual workshop: only the workshop differs", () => {
    const usual = newGameIn(11, startingScenario());
    const other = newGameIn(11, randomWorld(11));
    expect(other.orders).toEqual(usual.orders);
  });

  it("can be played to the end by the book", () => {
    for (const seed of [1, 2, 3]) {
      let state = newGameIn(seed, randomWorld(seed));
      while (state.phase === "planning") state = advanceWeek(releaseAllDue(state));
      expect(state.phase).toBe("over");
      expect(Number.isFinite(state.cash)).toBe(true);
    }
  });
});
