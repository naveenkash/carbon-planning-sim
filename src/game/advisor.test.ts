// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { advise, changes, hoursWaiting, KNOBS, routine, ticketKey } from "./advisor.ts";
import { addDays } from "./dates.ts";
import { playMoves, reset, worth } from "./env.ts";
import { advanceWeek, applyMove, currentPlan, newGame } from "./game.ts";
import type { GameState } from "./types.ts";
import { CREW, RUN_WEEKS } from "./world.ts";

/** A run played by the routine up to the Monday of `week`. */
function mondayOf(seed: number, week: number): GameState {
  let state = newGame(seed);
  while (state.week < week && state.phase === "planning") state = advanceWeek(routine(state).state);
  return state;
}

describe("routine", () => {
  it("gives moves that play again from the same Monday to the same week, none refused", () => {
    for (const week of [0, 3, 6]) {
      const monday = mondayOf(5, week);
      const planned = routine(monday);
      const again = playMoves(monday, planned.moves);
      expect(again.refused).toEqual([]);
      expect(again.state).toEqual(planned.state);
    }
  });

  it("leaves a held ticket alone and still starts the others", () => {
    const monday = mondayOf(3, 3);
    const started = routine(monday).moves.filter((move) => move.type === "release");
    expect(started.length).toBeGreaterThan(1);
    const before = currentPlan(monday).items.flatMap((item) => item.plannedOrders);
    const first = before.find((ticket) => ticket.id === (started[0] as { plannedOrderId: string }).plannedOrderId)!;
    const held = routine(monday, KNOBS, [ticketKey(first)]);
    const left = currentPlan(held.state).items.flatMap((item) => item.plannedOrders.map(ticketKey));
    expect(left).toContain(ticketKey(first));
    expect(held.moves.filter((move) => move.type === "release").length).toBeGreaterThan(0);
  });

  it("starts nothing in the last week that could only ship after the run", () => {
    const monday = mondayOf(5, RUN_WEEKS - 1);
    expect(monday.phase).toBe("planning");
    const lastDay = addDays(monday.scenario.today, 6);
    const tickets = currentPlan(monday).items.flatMap((item) => item.plannedOrders);
    for (const move of routine(monday).moves) {
      if (move.type !== "release") continue;
      const ticket = tickets.find((entry) => entry.id === move.plannedOrderId);
      // A ticket made after an earlier release has no entry here; one that was on Monday's list must be due in time.
      if (ticket) expect(ticket.dueDate <= lastDay).toBe(true);
    }
  });

  it("never leaves a station that has work with nobody all week", () => {
    for (const seed of [2, 9]) {
      for (const week of [2, 4, 6]) {
        const planned = routine(mondayOf(seed, week)).state;
        const waiting = hoursWaiting(planned);
        for (const person of CREW) {
          if (waiting[person.home] === 0) continue;
          const staffed = CREW.some((other) => (planned.roster[other.id] ?? []).includes(person.home));
          expect(staffed).toBe(true);
        }
      }
    }
  });

  it("puts last week's crew plan back, so one week's help does not empty a station the next", () => {
    const monday = mondayOf(4, 2);
    const moved = applyMove(monday, { type: "assign", personId: "bruno", day: "week", stationId: "saw" }).state;
    expect(routine(moved).state.roster.bruno).toEqual(routine(monday).state.roster.bruno);
  });
});

describe("hoursWaiting", () => {
  it("counts only the pieces a job has not made yet, and its setup only before the first piece", () => {
    const monday = newGame(1);
    const withJob = (done: number): GameState => ({
      ...monday,
      scenario: {
        ...monday.scenario,
        jobs: [
          {
            id: "j",
            itemId: "frame",
            quantity: 4,
            dueDate: null,
            deadlineType: "No Deadline",
            priority: 3,
            quantityComplete: { cut: 4, weld: 4, paint: done }
          }
        ]
      }
    });
    expect(hoursWaiting(withJob(0))).toEqual({ saw: 0, welder: 0, paint: 4 * 1.5 + 2, bench: 0 });
    expect(hoursWaiting(withJob(2)).paint).toBe(2 * 1.5);
    expect(hoursWaiting(withJob(4)).paint).toBe(0);
  });
});

describe("advise", () => {
  const quick = { horizon: 2, samples: 1, budget: 40 };

  it("is the routine alone when it may not look ahead", () => {
    const monday = mondayOf(6, 3);
    expect(advise(monday, { horizon: 0 }).moves).toEqual(routine(monday).moves);
  });

  it("gives moves the game takes, in an order that leads to the state it reports", () => {
    const monday = mondayOf(6, 4);
    const advice = advise(monday, quick);
    const again = playMoves(monday, advice.moves);
    expect(again.refused).toEqual([]);
    expect(again.state).toEqual(advice.state);
  });

  it("gives the same advice for the same Monday", () => {
    const monday = mondayOf(8, 3);
    expect(advise(monday, quick).moves).toEqual(advise(monday, quick).moves);
  });

  it("does not read the run's own future: the same Monday with other cards to come gets the same advice", () => {
    const monday = mondayOf(8, 3);
    const other = { ...monday, rng: { state: monday.rng.state ^ 0x1234567 } };
    expect(advise(other, quick).moves).toEqual(advise(monday, quick).moves);
  });

  it("stops at its budget", () => {
    const advice = advise(mondayOf(6, 4), { horizon: 2, samples: 1, budget: 5 });
    expect(advice.tried).toBeLessThanOrEqual(6);
  });

  it("has nothing to say once the run is over", () => {
    let state = reset(2, { spread: 0 });
    while (state.phase === "planning") state = advanceWeek(state);
    expect(advise(state, quick).moves).toEqual([]);
    expect(worth(advise(state, quick).state)).toBe(worth(state));
  });
});

describe("changes", () => {
  it("offers to hold each ticket the routine started and to decline each new order", () => {
    const monday = mondayOf(3, 3);
    const planned = routine(monday);
    const names = changes(monday, planned).map((change) => change.name);
    expect(planned.moves.some((move) => move.type === "release")).toBe(true);
    expect(names.some((name) => name.startsWith("hold "))).toBe(true);
    for (const id of monday.newOrderIds) expect(names).toContain(`decline ${id}`);
  });
});
