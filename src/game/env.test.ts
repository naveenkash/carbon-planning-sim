// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { observe, playMoves, reset, step, unseen, worth } from "./env.ts";
import { advanceWeek, newGame } from "./game.ts";

describe("the environment", () => {
  it("pays a week exactly what the run's score grew by", () => {
    let state = reset(5);
    let total = worth(state);
    for (let week = 0; week < 3; week++) {
      const result = step(state, []);
      total += result.reward;
      state = result.state;
    }
    expect(total).toBe(worth(state));
  });

  it("skips a move the game refuses and says why, and still plays the rest", () => {
    const state = reset(5);
    const played = playMoves(state, [
      { type: "rush", jobId: "no such job" },
      { type: "overtime", stationId: "bench", shift: "saturday" }
    ]);
    expect(played.refused).toHaveLength(1);
    expect(played.refused[0]!.why).toMatch(/not on the floor/);
    expect(played.state.overtime.bench).toBe("saturday");
  });

  it("ends when the run ends", () => {
    let result = step(reset(2), []);
    let weeks = 1;
    while (!result.done) {
      result = step(result.state, []);
      weeks++;
    }
    expect(weeks).toBeLessThanOrEqual(8);
    expect(step(result.state, []).reward).toBe(0);
  });

  it("with spread 0 is the game itself", () => {
    expect(reset(9, { spread: 0 })).toEqual(newGame(9));
  });
});

describe("unseen", () => {
  it("leaves the week being played as it is and draws another Monday after it", () => {
    const monday = advanceWeek(advanceWeek(newGame(4)));
    const real = advanceWeek(monday);
    const drawn = advanceWeek(unseen(monday, 0));
    expect(drawn.history.at(-1)).toEqual(real.history.at(-1));
    expect(drawn.cash).toBe(real.cash);
    const cards = (state: typeof real) =>
      JSON.stringify([state.orders.filter((o) => state.newOrderIds.includes(o.id)), state.chaos]);
    const futures = new Set([real, drawn, advanceWeek(unseen(monday, 1)), advanceWeek(unseen(monday, 2))].map(cards));
    expect(futures.size).toBeGreaterThan(1);
  });
});

describe("observe", () => {
  it("marks the tickets MRP wants started this week", () => {
    const seen = observe(newGame(3));
    expect(seen.tickets.length).toBeGreaterThan(0);
    expect(seen.tickets.some((ticket) => ticket.dueThisWeek)).toBe(true);
    expect(seen.weeksLeft).toBe(8);
  });
});
