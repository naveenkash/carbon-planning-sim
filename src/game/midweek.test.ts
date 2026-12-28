// SPDX-License-Identifier: AGPL-3.0-only
import * as fc from "fast-check";
import { describe, expect, it } from "vitest";
import { busyShop } from "./busy-shop.ts";
import { addDays, DAY_MS, dayToMs, HOUR_MS } from "./dates.ts";
import { EXPEDITE_FEE, OVERTIME_FEE } from "./economy.ts";
import { advanceWeek, applyMove, releaseAllDue } from "./game.ts";
import { type MidweekMove, samePast, stopTheClock } from "./midweek.ts";
import type { GameState, WeekReport } from "./types.ts";
import { CREW, STATIONS } from "./world.ts";

const shop = (seed = 7) => releaseAllDue(busyShop(seed));
/** Noon on a day of the week: 0 is Monday. */
const noon = (state: GameState, day: number) => dayToMs(state.scenario.today) + day * DAY_MS + 12 * HOUR_MS;
const report = (state: GameState) => state.history[state.history.length - 1]!;
const due = (state: GameState, poId: string) => state.scenario.purchaseOrders.find((po) => po.id === poId)?.dueDate;

/** The part of a week that had happened by `at`, written out on its own so the test does not lean on the code it checks. */
function past(week: WeekReport, at: number) {
  const today = addDays(week.startDay, Math.floor((at - dayToMs(week.startDay)) / DAY_MS));
  return {
    started: week.slots
      .filter((slot) => slot.start < at)
      .map((slot) => [slot.operationId, slot.jobId, slot.stationId, slot.start, slot.end <= at ? slot.end : "running"])
      .sort(),
    received: week.received.filter((entry) => entry.day < today),
    completed: week.completed.filter((entry) => entry.day < today),
    shipped: week.shipped.filter((entry) => entry.day < today)
  };
}

describe("stopTheClock", () => {
  it("a person moved on Wednesday changes Thursday and Friday, and nothing before", () => {
    const monday = shop();
    const at = noon(monday, 2);
    const result = stopTheClock(monday, at, { type: "assign", personId: "chen", stationId: "welder" });
    expect(result.refused).toBeUndefined();
    expect(result.weekStart.roster.chen).toEqual(["paint", "paint", "paint", "welder", "welder"]);
    // next week opens on the standing crew plan, not on the days this move changed
    expect(result.state.roster).toEqual(advanceWeek(monday).roster);
    const [old, now] = [report(advanceWeek(monday)), report(result.state)];
    expect(past(now, at)).toEqual(past(old, at));
    const later = (week: WeekReport) => week.slots.filter((slot) => slot.start >= at || slot.end > at);
    expect(later(now)).not.toEqual(later(old));
    expect(now.crew.welder![3]).toEqual(["Bruno", "Chen"]);
    expect(now.crew.welder![2]).toEqual(["Bruno"]);
  });

  it("a move on the last working day is refused: no day is left to change", () => {
    const monday = shop();
    for (const day of [4, 5, 6]) {
      const result = stopTheClock(monday, noon(monday, day), { type: "assign", personId: "chen", stationId: "welder" });
      expect(result.refused).toBe("The week has no working day left to change.");
    }
    // Thursday still has Friday.
    expect(
      stopTheClock(monday, noon(monday, 3), { type: "assign", personId: "chen", stationId: "welder" }).refused
    ).toBeUndefined();
  });

  it("a refused move gives back the same Monday and the week as it was", () => {
    const monday = shop();
    const result = stopTheClock(monday, noon(monday, 1), { type: "assign", personId: "asha", stationId: "paint" });
    expect(result.refused).toBe("Asha is not trained on the Paint Booth.");
    expect(result.weekStart).toBe(monday);
    expect(result.state).toEqual(advanceWeek(monday));
  });

  it("refuses a move that changes nothing, and a time outside the week", () => {
    const monday = shop();
    expect(
      stopTheClock(monday, noon(monday, 1), { type: "assign", personId: "chen", stationId: "paint" }).refused
    ).toBe("Chen is already at the Paint Booth for the rest of the week.");
    for (const at of [noon(monday, -1), noon(monday, 7), Number.NaN]) {
      expect(stopTheClock(monday, at, { type: "saturday", stationId: "bench" }).refused).toBe(
        "The clock can only stop inside this week."
      );
    }
  });

  it("skips the days a sick person is away, and refuses when no other day is left", () => {
    const sick: GameState = { ...shop(), chaos: { type: "out-sick", personId: "chen", days: 2 } };
    const result = stopTheClock(sick, noon(sick, 0), { type: "assign", personId: "chen", stationId: "welder" });
    expect(result.refused).toBeUndefined();
    expect(result.weekStart.roster.chen).toEqual(["paint", "paint", "welder", "welder", "welder"]);
    const away: GameState = { ...shop(), chaos: { type: "out-sick", personId: "chen", days: 5 } };
    expect(stopTheClock(away, noon(away, 2), { type: "assign", personId: "chen", stationId: "welder" }).refused).toBe(
      "Chen is away for the rest of the week."
    );
  });

  it("a Saturday shift opens the station on Saturday and is paid for", () => {
    const monday = shop();
    const at = noon(monday, 3);
    const result = stopTheClock(monday, at, { type: "saturday", stationId: "bench" });
    expect(result.refused).toBeUndefined();
    const [old, now] = [report(advanceWeek(monday)), report(result.state)];
    const saturday = addDays(monday.scenario.today, 5);
    const opensSaturday = (week: WeekReport) =>
      week.openHours.bench!.some((open) => new Date(open.start).toISOString().startsWith(saturday));
    expect(opensSaturday(old)).toBe(false);
    expect(opensSaturday(now)).toBe(true);
    expect(now.charges).toContainEqual({ label: "Saturday shift, Assembly Bench", amount: -OVERTIME_FEE.saturday });
    expect(past(now, at)).toEqual(past(old, at));
  });

  it("refuses a Saturday shift on Saturday, a second one, and one on top of evenings", () => {
    const monday = shop();
    expect(stopTheClock(monday, noon(monday, 5), { type: "saturday", stationId: "bench" }).refused).toBe(
      "Saturday has already begun."
    );
    const once = stopTheClock(monday, noon(monday, 1), { type: "saturday", stationId: "bench" }).weekStart;
    expect(stopTheClock(once, noon(once, 2), { type: "saturday", stationId: "bench" }).refused).toBe(
      "The Assembly Bench already works this Saturday."
    );
    const evenings = applyMove(monday, { type: "overtime", stationId: "bench", shift: "evening" }).state;
    const refused = stopTheClock(evenings, noon(evenings, 1), { type: "saturday", stationId: "bench" });
    expect(refused.refused).toBe(
      "The Assembly Bench already works evenings this week. A station gets one kind of overtime."
    );
    expect(refused.weekStart.overtime.bench).toBe("evening");
  });

  it("a truck asked for sooner comes the day after the clock stopped at the soonest", () => {
    const monday = shop();
    expect(due(monday, "PO-2")).toBe("2027-01-11");
    const at = noon(monday, 2);
    const result = stopTheClock(monday, at, { type: "expedite", poId: "PO-2" });
    expect(result.refused).toBeUndefined();
    // A week sooner would be this Monday, which is gone. Thursday is the first day still to come.
    expect(due(result.weekStart, "PO-2")).toBe("2027-01-07");
    const [old, now] = [report(advanceWeek(monday)), report(result.state)];
    expect(old.received.some((entry) => entry.poId === "PO-2")).toBe(false);
    expect(now.received).toContainEqual({ poId: "PO-2", itemId: "wheel", quantity: 36, day: "2027-01-07" });
    expect(now.charges).toContainEqual({ label: "Sooner delivery of PO-2", amount: -EXPEDITE_FEE });
    expect(past(now, at)).toEqual(past(old, at));
  });

  it("refuses a truck that cannot come sooner, has arrived, was asked once, or is not open", () => {
    const monday = shop();
    // PO-1 is due Thursday: on Wednesday the day after is Thursday, which is no sooner.
    expect(stopTheClock(monday, noon(monday, 2), { type: "expedite", poId: "PO-1" }).refused).toBe(
      "That order already arrives as soon as it can."
    );
    expect(due(stopTheClock(monday, noon(monday, 1), { type: "expedite", poId: "PO-1" }).weekStart, "PO-1")).toBe(
      "2027-01-06"
    );
    expect(stopTheClock(monday, noon(monday, 3), { type: "expedite", poId: "PO-1" }).refused).toBe(
      "That truck has already arrived."
    );
    expect(stopTheClock(monday, noon(monday, 1), { type: "expedite", poId: "PO-99" }).refused).toBe(
      "That purchase order is not open."
    );
    // In planning a second press takes the request back; in the middle of the week it must not.
    const asked = applyMove(monday, { type: "expedite", poId: "PO-2" }).state;
    const again = stopTheClock(asked, noon(asked, 1), { type: "expedite", poId: "PO-2" });
    expect(again.refused).toBe("The supplier has already brought that truck in sooner once.");
    expect(due(again.weekStart, "PO-2")).toBe(due(asked, "PO-2"));
  });

  it("a second stop in the same week builds on the first", () => {
    const monday = shop();
    const first = stopTheClock(monday, noon(monday, 1), { type: "saturday", stationId: "bench" });
    const second = stopTheClock(first.weekStart, noon(monday, 2), {
      type: "assign",
      personId: "chen",
      stationId: "welder"
    });
    expect(second.refused).toBeUndefined();
    expect(second.weekStart.overtime.bench).toBe("saturday");
    expect(second.weekStart.roster.chen![4]).toBe("welder");
    expect(past(report(second.state), noon(monday, 2))).toEqual(past(report(first.state), noon(monday, 2)));
  });

  it("refuses a move that would rewrite a step already started: with two benches, Thursday's crew decides which bench took Monday's job", () => {
    let monday = applyMove(shop(), { type: "machine", stationId: "bench" }).state;
    monday = applyMove(monday, { type: "assign", personId: "asha", day: "week", stationId: "bench-2" }).state;
    const at = noon(monday, 3);
    const result = stopTheClock(monday, at, { type: "assign", personId: "dara", stationId: "paint" });
    expect(result.refused).toBe("That would change what has already happened this week.");
    expect(result.weekStart).toBe(monday);
    expect(result.state).toEqual(advanceWeek(monday));
    // The refusal is true: played from Monday with that move, the days before Thursday come out differently.
    const forced = advanceWeek(
      applyMove(monday, { type: "assign", personId: "dara", day: 4, stationId: "paint" }).state
    );
    expect(past(report(forced), at)).not.toEqual(past(report(advanceWeek(monday)), at));
  });

  it("samePast sees a moved step, a step that ended early, and a changed truck, and allows a running step to end at another time", () => {
    const week = report(advanceWeek(shop()));
    const at = noon(shop(), 2);
    const running = week.slots.find((slot) => slot.start < at && slot.end > at)!;
    const done = week.slots.find((slot) => slot.end <= at)!;
    const swap = (target: typeof running, change: Partial<typeof running>): WeekReport => ({
      ...week,
      slots: week.slots.map((slot) => (slot === target ? { ...slot, ...change } : slot))
    });
    expect(samePast(week, week, at)).toBe(true);
    expect(samePast(week, swap(running, { end: running.end + HOUR_MS }), at)).toBe(true);
    expect(samePast(week, swap(running, { end: at - HOUR_MS }), at)).toBe(false);
    expect(samePast(week, swap(running, { stationId: "paint" }), at)).toBe(false);
    expect(samePast(week, swap(done, { start: done.start + HOUR_MS }), at)).toBe(false);
    expect(samePast(week, swap(done, { end: done.end - HOUR_MS }), at)).toBe(false);
    expect(samePast(week, { ...week, slots: week.slots.filter((slot) => slot !== done) }, at)).toBe(false);
    const truck = { poId: "PO-9", itemId: "wheel", quantity: 4, day: addDays(week.startDay, 1) };
    expect(samePast(week, { ...week, received: [truck, ...week.received] }, at)).toBe(false);
    // The same truck on the day the clock stopped, or later, is not the past.
    expect(
      samePast(week, { ...week, received: [...week.received, { ...truck, day: addDays(week.startDay, 2) }] }, at)
    ).toBe(true);
  });

  it("whatever the move and the moment, a move that is played leaves the past as it was", () => {
    const seeds = [1, 7, 36];
    const shops = new Map(seeds.map((seed) => [seed, shop(seed)]));
    const played = new Map(seeds.map((seed) => [seed, report(advanceWeek(shops.get(seed)!))]));
    const move: fc.Arbitrary<MidweekMove> = fc.oneof(
      fc.record({
        type: fc.constant("assign" as const),
        personId: fc.constantFrom(...CREW.map((person) => person.id)),
        stationId: fc.constantFrom(...STATIONS, null)
      }),
      fc.record({ type: fc.constant("saturday" as const), stationId: fc.constantFrom(...STATIONS) }),
      fc.record({
        type: fc.constant("expedite" as const),
        poId: fc.constantFrom("PO-1", "PO-2", "PO-3", "PO-4", "PO-5")
      })
    );
    const seen = { assign: 0, saturday: 0, expedite: 0 };
    fc.assert(
      fc.property(fc.constantFrom(...seeds), fc.integer({ min: 0, max: 7 * 24 - 1 }), move, (seed, hour, chosen) => {
        const monday = shops.get(seed)!;
        const at = dayToMs(monday.scenario.today) + hour * HOUR_MS;
        const result = stopTheClock(monday, at, chosen);
        if (result.refused) {
          expect(result.weekStart).toBe(monday);
          expect(report(result.state)).toEqual(played.get(seed));
          return;
        }
        seen[chosen.type]++;
        expect(past(report(result.state), at)).toEqual(past(played.get(seed)!, at));
      }),
      { numRuns: 150, seed: 20270104 }
    );
    // Each move type was really played, not only refused.
    expect(Object.values(seen).every((count) => count > 0)).toBe(true);
  });
});
