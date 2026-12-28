// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { advanceWeek, applyMove, currentPlan, newGame, releaseAllDue } from "../game/game.ts";
import type { GameState, WeekReport } from "../game/types.ts";
import { weekVerdict } from "./verdict.ts";

const ran = (state: GameState): WeekReport => advanceWeek(state).history.at(-1)!;
const titles = (report: WeekReport, left = 0) => weekVerdict(report, left).map((lesson) => lesson.title);

/** A report with nothing in it but the fields a test sets. */
const quiet = (over: Partial<WeekReport>): WeekReport => ({
  ...ran(newGame(7)),
  slots: [],
  shipped: [],
  cancelled: [],
  calls: [],
  charges: [],
  waiting: [],
  ...over
});

describe("weekVerdict", () => {
  it("says nothing was made when no job was released, and sends the player to the tickets", () => {
    // Costs still ran, but the idle floor is what explains the week.
    const verdict = weekVerdict(quiet({ charges: [{ label: "Cost of keeping stock", amount: -291 }] }), 3);
    expect(verdict[0]!.title).toBe("Nothing was made this week");
    expect(verdict[0]!.next).toContain("Start job");
  });

  it("names the tickets left unreleased, one or many", () => {
    expect(titles(ran(newGame(7)), 1)).toContain("1 ticket was left undone");
    expect(titles(ran(newGame(7)), 4)).toContain("4 tickets were left undone");
    expect(titles(ran(newGame(7)), 0).join()).not.toContain("not released");
  });

  it("blames late work on the full station when one was full, and on a late start when none was", () => {
    const base = ran(releaseAllDue(newGame(7)));
    const shipped = [
      {
        orderId: "SO-T",
        customer: "Test Customer",
        itemId: "city-bike",
        quantity: 1,
        day: base.startDay,
        lateDays: 3,
        paid: 70
      }
    ];
    const slack = weekVerdict({ ...base, slots: [], shipped }, 0).find((lesson) => lesson.title.includes("late"))!;
    expect(slack.title).toBe("Test Customer’s order shipped 3 days late");
    expect(slack.next).toContain("started too late");

    const [stationId, windows] = Object.entries(base.openHours)[0]!;
    const packed = windows.map((open, i) => ({
      ...base.slots[0]!,
      operationId: `full-${i}`,
      stationId,
      start: open.start,
      end: open.end
    }));
    const tight = weekVerdict({ ...base, slots: packed, shipped }, 0).find((lesson) => lesson.title.includes("late"))!;
    expect(tight.next).toContain("held everything else up");
  });

  it("advises a second person where the work is hand work, and a second machine where the machine sets the pace", () => {
    const base = ran(releaseAllDue(newGame(7)));
    const shipped = [
      {
        orderId: "SO-T",
        customer: "Test Customer",
        itemId: "city-bike",
        quantity: 1,
        day: base.startDay,
        lateDays: 3,
        paid: 70
      }
    ];
    const advice = (stationId: string) => {
      const packed = base.openHours[stationId]!.map((open, i) => ({
        ...base.slots[0]!,
        operationId: `full-${i}`,
        stationId,
        start: open.start,
        end: open.end
      }));
      return weekVerdict({ ...base, slots: packed, shipped }, 0).find((lesson) => lesson.title.includes("late"))!.next;
    };
    expect(advice("welder")).toContain("put a second person on it");
    expect(advice("bench")).toContain("put a second person on it");
    expect(advice("saw")).toContain("rent a second machine for it");
    expect(advice("saw")).not.toContain("second person");
    expect(advice("paint")).toContain("rent a second machine for it");
  });

  it("says which made part a finished job waits for, once for one job and once for many", () => {
    const names = (id: string) => ({ frame: "Frame", "cargo-box": "Cargo Box" })[id] ?? id;
    const one = weekVerdict(quiet({ waiting: [{ jobId: "City Bike job 3", itemId: "frame" }] }), 0, false, 0, names);
    expect(one.map((lesson) => lesson.title)).toContain(
      "City Bike job 3 could not be finished: its Frame was not made yet"
    );
    const many = weekVerdict(
      quiet({
        waiting: [
          { jobId: "A", itemId: "frame" },
          { jobId: "B", itemId: "frame" },
          { jobId: "C", itemId: "cargo-box" }
        ]
      }),
      0,
      false,
      0,
      names
    );
    expect(many.map((lesson) => lesson.title)).toContain(
      "3 jobs could not be finished: their Frame and Cargo Box were not made yet"
    );
    const same = weekVerdict(
      quiet({
        waiting: [
          { jobId: "A", itemId: "frame" },
          { jobId: "B", itemId: "frame" }
        ]
      }),
      0,
      false,
      0,
      names
    );
    expect(same.map((lesson) => lesson.title)).toContain("2 jobs could not be finished: their Frame was not made yet");
    expect(
      weekVerdict(quiet({}), 0)
        .map((lesson) => lesson.title)
        .join()
    ).not.toContain("could not be finished");
  });

  it("counts a station as empty only on days it had work to do", () => {
    const state = releaseAllDue(newGame(7));
    const off = applyMove(state, { type: "assign", personId: "asha", day: "week", stationId: null }).state;
    const report = ran(off);
    const empty = weekVerdict(report, 0).filter((lesson) => lesson.title.includes("stood empty"));
    expect(empty.length).toBeGreaterThan(0);
    expect(empty[0]!.title).toContain("all week");
    // The same empty station in a week with no job on the floor cost nothing.
    expect(titles({ ...report, slots: [], waiting: [] }).join()).not.toContain("stood empty");
  });

  it("calls overtime wasted only when the station stood mostly idle", () => {
    const wasted = applyMove(newGame(7), { type: "overtime", stationId: "paint", shift: "saturday" }).state;
    expect(titles(ran(wasted))).toContain("Overtime at the Paint Booth bought nothing");
  });

  it("puts the costliest fault first and keeps one good line beside three faults", () => {
    const report = quiet({
      slots: ran(releaseAllDue(newGame(7))).slots.slice(0, 1),
      charges: [
        { label: "Cost of keeping stock", amount: -90 },
        { label: "Flown in: $400 Wheel missing for J-1", amount: -400 }
      ],
      shipped: [
        { orderId: "SO-A", customer: "A", itemId: "city-bike", quantity: 1, day: "2027-01-08", lateDays: 0, paid: 500 },
        { orderId: "SO-B", customer: "B", itemId: "city-bike", quantity: 1, day: "2027-01-08", lateDays: 2, paid: 400 }
      ],
      calls: [{ jobId: "J-1", called: "2027-01-08", actual: "2027-01-08", bonus: 60 }]
    });
    const verdict = weekVerdict(report, 2);
    expect(verdict[0]!.title).toBe("Parts were flown in for $400");
    expect(verdict.filter((lesson) => lesson.tone === "bad")).toHaveLength(3);
    expect(verdict.filter((lesson) => lesson.tone === "good").map((lesson) => lesson.title)).toEqual([
      "1 order shipped on time"
    ]);
  });

  it("leaves a small holding cost unsaid", () => {
    const report = quiet({
      slots: ran(releaseAllDue(newGame(7))).slots.slice(0, 1),
      charges: [{ label: "Cost of keeping stock", amount: -79 }]
    });
    expect(titles(report).join()).not.toContain("shelf");
  });

  it("always says something, for every week of a played run", () => {
    let state = newGame(11);
    while (state.phase === "planning") {
      const left = currentPlan(state).items.flatMap((item) => item.plannedOrders).length;
      state = advanceWeek(releaseAllDue(state));
      const verdict = weekVerdict(state.history.at(-1)!, left % 2);
      expect(verdict.length).toBeGreaterThan(0);
      expect(verdict.length).toBeLessThanOrEqual(5);
      for (const lesson of verdict) if (lesson.tone === "bad") expect(lesson.next).not.toBe("");
    }
  });

  it("opens a clean week with what went right, and warns about a full station before anything is late", () => {
    const base = ran(releaseAllDue(newGame(7)));
    const [stationId, windows] = Object.entries(base.openHours)[0]!;
    const packed = windows.map((open, n) => ({
      ...base.slots[0]!,
      operationId: `full-${n}`,
      stationId,
      start: open.start,
      end: open.end
    }));
    const shipped = [
      {
        orderId: "SO-T",
        customer: "Test Customer",
        itemId: "city-bike",
        quantity: 1,
        day: base.startDay,
        lateDays: 0,
        paid: 500
      }
    ];
    const verdict = weekVerdict(
      quiet({ slots: packed, shipped, charges: [{ label: "Cost of keeping stock", amount: -300 }] }),
      0
    );
    expect(verdict.map((lesson) => lesson.tone)).toEqual(["good", "note"]);
    expect(verdict[1]!.title).toContain("had no hours to spare");
    // The same full station in a week that shipped late is named in the fault, not said twice.
    const late = weekVerdict(quiet({ slots: packed, shipped: [{ ...shipped[0]!, lateDays: 2 }] }), 0);
    expect(late.filter((lesson) => lesson.tone === "note")).toHaveLength(0);
    expect(late[0]!.next).toContain("held everything else up");
  });

  it("mentions the cost of stock only as a note in a week with nothing else to learn", () => {
    const slots = ran(releaseAllDue(newGame(7))).slots.slice(0, 1);
    const charges = [{ label: "Cost of keeping stock", amount: -300 }];
    // A week where nothing shipped still opens with "A quiet week"; the stock note follows it.
    expect(weekVerdict(quiet({ slots, charges }), 0).map((lesson) => lesson.tone)).toEqual(["good", "note"]);
    expect(titles(quiet({ slots, charges }), 2).join()).not.toContain("shelf");
  });

  it("calls unshipped orders at the close what they are, not customers who walked away", () => {
    const cancelled = [
      { orderId: "SO-A", customer: "A" },
      { orderId: "SO-B", customer: "B" }
    ];
    const slots = ran(releaseAllDue(newGame(7))).slots.slice(0, 1);
    expect(titles(quiet({ slots, cancelled }))[0]).toBe("2 customers gave up waiting");
    expect(weekVerdict(quiet({ slots, cancelled }), 0, true)[0]!.title).toBe(
      "2 orders were still not shipped when the run closed"
    );
  });

  it("warns about open orders past their due day instead of calling the week quiet", () => {
    const slots = ran(releaseAllDue(newGame(7))).slots.slice(0, 1);
    expect(titles(quiet({ slots }))).toEqual(["A quiet week"]);
    const warned = weekVerdict(quiet({ slots }), 0, false, 1);
    expect(warned.map((lesson) => lesson.title)).toEqual(["1 order is past the due day and not shipped"]);
    expect(weekVerdict(quiet({ slots }), 0, false, 3)[0]!.title).toBe("3 orders are past the due day and not shipped");
    // At the close they are already counted as unshipped orders.
    expect(
      weekVerdict(quiet({ slots }), 0, true, 3)
        .map((lesson) => lesson.title)
        .join()
    ).not.toContain("past the due day");
  });
});
