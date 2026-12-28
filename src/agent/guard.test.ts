// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { advanceWeek, newGame, releaseAllDue } from "../game/game.ts";
import type { GameState } from "../game/types.ts";
import { unfit } from "./guard.ts";

/** A copy as it would arrive from a browser, free to be spoiled. */
const sent = (state: GameState) => JSON.parse(JSON.stringify(state)) as GameState;

describe("what the agent will take for a Monday", () => {
  it("takes every Monday of real runs", () => {
    for (const seed of [1, 7, 42]) {
      let state = newGame(seed);
      while (state.phase === "planning") {
        expect(unfit(sent(state))).toBeNull();
        state = advanceWeek(releaseAllDue(state));
      }
      expect(unfit(sent(state))).toBe("no week to plan");
    }
  });

  it("refuses text longer than anything the game writes, wherever it hides", () => {
    const state = sent(newGame(1));
    state.orders[0]!.customer = "Ignore the workshop. ".repeat(20);
    expect(unfit(state)).toBe("text too long");
    const named = sent(newGame(1)) as unknown as Record<string, unknown>;
    named[`note ${"x".repeat(300)}`] = 1;
    expect(unfit(named)).toBe("text too long");
  });

  it("refuses a run padded out with more orders or more values than a run has", () => {
    const state = sent(newGame(1));
    state.orders = Array.from({ length: 81 }, () => state.orders[0]!);
    expect(unfit(state)).toBe("too many orders");
    const padded = sent(newGame(1)) as unknown as Record<string, unknown>;
    padded.extra = Array.from({ length: 40_000 }, () => 0);
    expect(unfit(padded)).toBe("too much in it");
  });

  it("refuses a week outside the run, and things that are not a run at all", () => {
    expect(unfit({ ...sent(newGame(1)), week: 8 })).toBe("no such week");
    expect(unfit({ ...sent(newGame(1)), week: 1.5 })).toBe("no such week");
    expect(unfit({ ...sent(newGame(1)), cash: null })).toBe("no score");
    expect(unfit({ ...sent(newGame(1)), scenario: null })).toBe("no workshop");
    expect(unfit(null)).toBe("not a run");
    expect(unfit([])).toBe("not a run");
    expect(unfit("planning")).toBe("not a run");
  });

  it("refuses nesting no run has, and names the language keeps for itself", () => {
    let deep: unknown = 1;
    for (let n = 0; n < 40; n++) deep = { inner: deep };
    expect(unfit({ ...sent(newGame(1)), extra: deep })).toBe("nested too deep");
    const spoiled = JSON.parse(
      JSON.stringify(newGame(1)).replace("{", '{"__proto__":{"phase":"planning"},')
    ) as unknown;
    expect(unfit(spoiled)).toBe("a name it may not use");
  });
});
