// SPDX-License-Identifier: AGPL-3.0-only
import { scheduleScenario } from "@engine";
import * as fc from "fast-check";
import { describe, expect, it } from "vitest";
import { busyShop } from "./busy-shop.ts";
import { addDays, DAY_MS, HOUR_MS } from "./dates.ts";
import { EXPEDITE_FEE, GOODWILL, OVERTIME_FEE, RUSH_FEE, TRAINING_FEE } from "./economy.ts";
import {
  abilitiesOf,
  advanceWeek,
  applyMove,
  crewAt,
  currentPlan,
  isAway,
  newGame,
  placeJob,
  plannedCharges,
  releaseAllDue,
  staffedHours,
  weekScenario,
  weekSchedule
} from "./game.ts";
import type { GameState, Move, ReorderChange } from "./types.ts";
import { FORECAST_FROM_WEEK, RUN_WEEKS, START_DAY, STATIONS, UNIT_VALUE } from "./world.ts";

const play = (state: GameState, move: Move) => applyMove(state, move).state;

/** Releases everything MRP suggests, then runs the week. */
function releaseAllAndRun(state: GameState): GameState {
  for (let guard = 0; guard < 50; guard++) {
    const order = currentPlan(state).items.flatMap((i) => i.plannedOrders)[0];
    if (!order) break;
    const next = play(state, { type: "release", plannedOrderId: order.id });
    if (next === state) break;
    state = next;
  }
  return advanceWeek(state);
}

const runToEnd = (seed: number, step = releaseAllAndRun) => {
  let state = newGame(seed);
  for (let guard = 0; guard < 20 && state.phase === "planning"; guard++) {
    state = step(state);
  }
  return state;
};

const stockValue = (state: GameState) =>
  state.scenario.items.reduce((sum, item) => sum + item.onHand * (UNIT_VALUE[item.id] ?? 0), 0);

describe("a new run", () => {
  it("deals the same orders and luck for the same seed", () => {
    expect(runToEnd(7)).toEqual(runToEnd(7));
  });

  it("deals a different run for another seed", () => {
    expect(runToEnd(7).history).not.toEqual(runToEnd(8).history);
  });

  it("opens with one order, then two, then three, on every seed", () => {
    for (const seed of [1, 7, 36, 99]) {
      let state = newGame(seed);
      const arrived: number[] = [];
      for (let week = 0; week < 4; week++) {
        // A rush order is bad luck dealt on top, not part of the week's count.
        arrived.push(state.orders.filter((order) => state.newOrderIds.includes(order.id) && !order.rush).length);
        state = advanceWeek(state);
      }
      expect(arrived.slice(0, 3)).toEqual([1, 2, 3]);
      expect(arrived[3]).toBeGreaterThanOrEqual(3);
    }
  });

  it("starts on a Monday with one order and no bad luck", () => {
    const state = newGame(1);
    expect(state.scenario.today).toBe(START_DAY);
    expect(state.orders.length).toBe(1);
    expect(state.chaos).toBeNull();
    expect(state.scenario.salesOrders.map((o) => o.id)).toEqual(state.orders.map((o) => o.id));
  });

  it.each([Number.NaN, -1, 1e20, 0.5])("accepts %s as a seed", (seed) => {
    expect(runToEnd(seed).phase).toBe("over");
  });
});

describe("advanceWeek", () => {
  it("ends the run after the last week, and then changes nothing", () => {
    const over = runToEnd(3);
    expect(over.phase).toBe("over");
    expect(over.week).toBeLessThanOrEqual(RUN_WEEKS);
    expect(advanceWeek(over)).toBe(over);
    expect(applyMove(over, { type: "rush", jobId: "J-1" }).refused).toBe("The run is over.");
  });

  it("moves today on by seven days and the forecast down by one week", () => {
    const before = newGame(1);
    const after = advanceWeek(before);
    expect(after.scenario.today).toBe(addDays(START_DAY, 7));
    const weekOne = before.scenario.forecasts.find((f) => f.itemId === "city-bike" && f.week === 1);
    expect(after.scenario.forecasts.find((f) => f.itemId === "city-bike" && f.week === 0)?.quantity).toBe(
      weekOne?.quantity
    );
    expect(after.scenario.forecasts.every((f) => f.week >= 0)).toBe(true);
  });

  it("releases nothing by itself: a planned order is only a ticket", () => {
    const before = newGame(1);
    const after = advanceWeek(before);
    const known = new Set(before.scenario.jobs.map((job) => job.id));
    expect(after.scenario.jobs.filter((job) => !known.has(job.id))).toEqual([]);
    expect(after.scenario.purchaseOrders.length).toBeLessThanOrEqual(before.scenario.purchaseOrders.length);
  });

  it("changes cash by exactly the charges it lists, every week", () => {
    fc.assert(
      fc.property(fc.integer({ min: 0, max: 5000 }), (seed) => {
        const over = runToEnd(seed);
        for (const report of over.history) {
          const listed = report.charges.reduce((sum, c) => sum + c.amount, 0);
          expect(report.cashAfter - report.cashBefore).toBeCloseTo(listed, 6);
        }
        expect(over.cash).toBe(over.history.at(-1)?.cashAfter);
      }),
      { numRuns: 25 }
    );
  });

  it("never lets stock go negative or a count go unreadable", () => {
    fc.assert(
      fc.property(fc.integer({ min: 0, max: 5000 }), (seed) => {
        let state = newGame(seed);
        while (state.phase === "planning") {
          state = releaseAllAndRun(state);
          for (const item of state.scenario.items) {
            expect(item.onHand).toBeGreaterThanOrEqual(0);
            expect(Number.isFinite(item.onHand)).toBe(true);
          }
          expect(Number.isFinite(state.cash)).toBe(true);
        }
      }),
      { numRuns: 25 }
    );
  });

  it("keeps the engine's sales orders and the order cards the same set", () => {
    fc.assert(
      fc.property(fc.integer({ min: 0, max: 5000 }), (seed) => {
        let state = newGame(seed);
        while (state.phase === "planning") {
          expect(state.scenario.salesOrders.map((o) => o.id).sort()).toEqual(state.orders.map((o) => o.id).sort());
          state = releaseAllAndRun(state);
        }
      }),
      { numRuns: 25 }
    );
  });

  it("receives a truck on its day, pays for it and counts the stock once", () => {
    const before = busyShop(1);
    const wheels = before.scenario.items.find((i) => i.id === "wheel")!.onHand;
    const after = advanceWeek(before);
    const report = after.history[0]!;
    expect(report.received.filter((r) => r.poId === "PO-1")).toEqual([
      { poId: "PO-1", itemId: "wheel", quantity: 8, day: "2027-01-07" }
    ]);
    expect(report.charges).toContainEqual({
      label: "Paid for 8 Wheel (PO-1)",
      amount: -8 * UNIT_VALUE.wheel!
    });
    expect(after.scenario.purchaseOrders.map((po) => po.id)).not.toContain("PO-1");
    expect(after.scenario.items.find((i) => i.id === "wheel")!.onHand).toBe(wheels + 8);
  });

  it("carries a job's progress into the next week and finishes it once", () => {
    let state = busyShop(1);
    const make = currentPlan(state)
      .items.flatMap((i) => i.plannedOrders)
      .find((o) => o.type === "Make" && o.itemId === "frame");
    expect(make).toBeDefined();
    state = play(state, { type: "release", plannedOrderId: make!.id });
    const jobId = state.scenario.jobs[0]!.id;
    let finishedIn = 0;
    for (let week = 0; week < RUN_WEEKS && state.phase === "planning"; week++) {
      state = advanceWeek(state);
      if (state.history.at(-1)?.completed.some((c) => c.jobId === jobId)) {
        finishedIn++;
      }
    }
    expect(finishedIn).toBe(1);
    expect(state.scenario.jobs.some((j) => j.id === jobId)).toBe(false);
  });

  it("charges holding cost on what is left on the shelf", () => {
    const after = advanceWeek(newGame(1));
    const holding = after.history[0]!.charges.find((c) => c.label === "Cost of keeping stock");
    expect(holding?.amount).toBeCloseTo(-stockValue(after) * 0.04, 2);
  });
});

describe("shipping", () => {
  /** A run with one order for stock that is on the shelf. */
  const withOrder = (promisedDate: string, quantity = 2): GameState => {
    const state = busyShop(1);
    const card = {
      id: "SO-T",
      customer: "Test Customer",
      itemId: "city-bike" as const,
      quantity,
      promisedDate,
      payout: 1000,
      rush: false
    };
    return {
      ...state,
      orders: [card],
      newOrderIds: [],
      scenario: {
        ...state.scenario,
        salesOrders: [{ id: card.id, itemId: card.itemId, quantity, promisedDate }]
      }
    };
  };

  it("ships an order due this week from stock, in full, on time", () => {
    const after = advanceWeek(withOrder(addDays(START_DAY, 4)));
    expect(after.history[0]!.shipped).toMatchObject([{ orderId: "SO-T", lateDays: 0, paid: 1000 }]);
    expect(after.orders.map((o) => o.id)).not.toContain("SO-T");
    expect(after.goodwill).toBe(50 + GOODWILL.onTime);
  });

  it("holds an order that is due next week, on the last day in and first day out", () => {
    const dueSunday = advanceWeek(withOrder(addDays(START_DAY, 6)));
    expect(dueSunday.history[0]!.shipped).toHaveLength(1);
    const dueNextMonday = advanceWeek(withOrder(addDays(START_DAY, 7)));
    expect(dueNextMonday.history[0]!.shipped).toEqual([]);
    expect(dueNextMonday.orders.map((o) => o.id)).toContain("SO-T");
  });

  it("pays less for each day late, and never less than nothing", () => {
    const threeLate = advanceWeek(withOrder(addDays(START_DAY, -3)));
    expect(threeLate.history[0]!.shipped[0]).toMatchObject({
      lateDays: 3,
      paid: 700
    });
    // Overdue by more than the whole payout is worth, but not yet cancelled.
    const veryLate = advanceWeek(withOrder(addDays(START_DAY, -12)));
    expect(veryLate.history[0]!.shipped[0]).toMatchObject({
      lateDays: 12,
      paid: 0
    });
  });

  it("does not ship part of an order", () => {
    const before = withOrder(addDays(START_DAY, 4), 1);
    const have = before.scenario.items.find((i) => i.id === "city-bike")!.onHand;
    before.orders[0]!.quantity = have + 1;
    const after = advanceWeek(before);
    expect(after.history[0]!.shipped).toEqual([]);
    expect(after.scenario.items.find((i) => i.id === "city-bike")!.onHand).toBe(have);
    // one fewer and it goes
    before.orders[0]!.quantity = have;
    expect(advanceWeek(before).history[0]!.shipped).toHaveLength(1);
  });

  it("cancels an order more than two weeks late, and keeps one exactly two weeks late", () => {
    // Next Monday is day 7: 14 days late is kept, 15 is lost.
    const kept = advanceWeek(withOrder(addDays(START_DAY, -7), 99));
    expect(kept.history[0]!.cancelled).toEqual([]);
    const lost = advanceWeek(withOrder(addDays(START_DAY, -8), 99));
    expect(lost.history[0]!.cancelled).toEqual([{ orderId: "SO-T", customer: "Test Customer" }]);
    expect(lost.orders.map((o) => o.id)).not.toContain("SO-T");
    expect(lost.scenario.salesOrders.map((o) => o.id)).not.toContain("SO-T");
    expect(lost.goodwill).toBe(50 + GOODWILL.cancelled);
    expect(lost.history[0]!.charges).toContainEqual({
      label: "Penalty: Test Customer cancelled SO-T",
      amount: -250
    });
  });
});

describe("the opening shop", () => {
  it("has an empty floor, no trucks, and one ticket: the bikes its one order asks for", () => {
    for (const seed of [1, 7, 36, 99, 5]) {
      const state = newGame(seed);
      expect(state.scenario.jobs).toEqual([]);
      expect(state.scenario.purchaseOrders).toEqual([]);
      const order = state.orders[0]!;
      const tickets = currentPlan(state).items.flatMap((i) => i.plannedOrders);
      expect(tickets.map((o) => [o.type, o.itemId, o.quantity])).toEqual([["Make", order.itemId, order.quantity]]);
      // The first order leaves two weeks, so its ticket is to do this week and is not late.
      expect(order.promisedDate).toBe(addDays(state.scenario.today, 18));
      expect(tickets[0]!.releaseDate >= state.scenario.today).toBe(true);
      expect(tickets[0]!.releaseDate <= addDays(state.scenario.today, 6)).toBe(true);
    }
  });

  it("gets its sales forecast on the third Monday, and more tickets with it", () => {
    let state = newGame(1);
    for (let week = 0; week < FORECAST_FROM_WEEK; week++) {
      expect(state.scenario.forecasts).toEqual([]);
      state = advanceWeek(state);
    }
    expect(state.week).toBe(FORECAST_FROM_WEEK);
    expect(state.scenario.forecasts.length).toBeGreaterThan(0);
    expect(state.scenario.forecasts.every((row) => row.week >= 1)).toBe(true);
  });

  it("is the same shop for every seed", () => {
    expect(newGame(1).scenario.jobs).toEqual(newGame(99).scenario.jobs);
    expect(newGame(1).scenario.items).toEqual(newGame(99).scenario.items);
  });
});

describe("a job whose hours are done", () => {
  /** One city-bike job with every hour done, and chosen stock of its parts. */
  const assembled = (frames: number, wheels: number): GameState => {
    const state = newGame(1);
    return {
      ...state,
      orders: [],
      newOrderIds: [],
      scenario: {
        ...state.scenario,
        salesOrders: [],
        purchaseOrders: [],
        items: state.scenario.items.map((item) =>
          item.id === "frame"
            ? { ...item, onHand: frames }
            : item.id === "wheel"
              ? { ...item, onHand: wheels }
              : item.id === "city-bike"
                ? { ...item, onHand: 0 }
                : item
        ),
        jobs: [
          {
            id: "J-T",
            itemId: "city-bike",
            quantity: 2,
            dueDate: START_DAY,
            deadlineType: "Hard Deadline",
            priority: 1,
            quantityComplete: { assemble: 2 }
          }
        ]
      }
    };
  };
  const bikes = (state: GameState) => state.scenario.items.find((i) => i.id === "city-bike")!.onHand;

  it("goes to stock and uses its parts when they are there", () => {
    const after = advanceWeek(assembled(2, 4));
    expect(after.history[0]!.completed.map((c) => c.jobId)).toEqual(["J-T"]);
    expect(bikes(after)).toBe(2);
    expect(after.scenario.jobs).toEqual([]);
    expect(after.scenario.items.find((i) => i.id === "frame")!.onHand).toBe(0);
    expect(after.history[0]!.charges.filter((c) => c.label.startsWith("Air"))).toEqual([]);
  });

  it("waits for a part the shop makes, one short, and charges no air freight", () => {
    const after = advanceWeek(assembled(1, 4));
    const report = after.history[0]!;
    expect(report.completed).toEqual([]);
    expect(report.waiting).toEqual([{ jobId: "J-T", itemId: "frame" }]);
    expect(report.headline).toMatch(/^J-T had its hours done but no Frame/);
    expect(bikes(after)).toBe(0);
    expect(after.scenario.jobs.map((j) => j.id)).toEqual(["J-T"]);
    expect(after.scenario.items.find((i) => i.id === "frame")!.onHand).toBe(1);
    expect(report.charges.filter((c) => c.label.startsWith("Air"))).toEqual([]);
  });

  it("finishes in a later week, once, when the part has arrived", () => {
    const held = advanceWeek(assembled(1, 4));
    const stocked: GameState = {
      ...held,
      orders: [],
      newOrderIds: [],
      scenario: {
        ...held.scenario,
        salesOrders: [],
        items: held.scenario.items.map((item) => (item.id === "frame" ? { ...item, onHand: 2 } : item))
      }
    };
    const after = advanceWeek(stocked);
    expect(after.history[1]!.completed.map((c) => c.jobId)).toEqual(["J-T"]);
    expect(after.history[1]!.waiting).toEqual([]);
    expect(bikes(after)).toBe(2);
    expect(
      advanceWeek({ ...after, orders: [], scenario: { ...after.scenario, salesOrders: [] } }).history[2]!.completed.map(
        (c) => c.jobId
      )
    ).not.toContain("J-T");
  });

  it("flies in a bought part that is missing, at three times its value", () => {
    const after = advanceWeek(assembled(2, 3));
    expect(after.history[0]!.completed.map((c) => c.jobId)).toEqual(["J-T"]);
    expect(after.history[0]!.charges).toContainEqual({
      label: "Flown in: 1 Wheel missing for J-T",
      amount: -3 * UNIT_VALUE.wheel!
    });
    expect(after.scenario.items.find((i) => i.id === "wheel")!.onHand).toBe(0);
  });
});

describe("numbering", () => {
  it("never gives two jobs or two trucks the same number in a run", () => {
    let state = newGame(5);
    const jobs = new Set<string>();
    const trucks = new Set(state.scenario.purchaseOrders.map((po) => po.id));
    const before = new Set(state.scenario.jobs.map((job) => job.id));
    while (state.phase === "planning") {
      const known = new Set([
        ...state.scenario.jobs.map((j) => j.id),
        ...state.scenario.purchaseOrders.map((p) => p.id)
      ]);
      state = releaseAllDue(state);
      for (const job of state.scenario.jobs) {
        if (known.has(job.id)) continue;
        expect(jobs.has(job.id) || before.has(job.id)).toBe(false);
        jobs.add(job.id);
      }
      for (const po of state.scenario.purchaseOrders) {
        if (known.has(po.id)) continue;
        expect(trucks.has(po.id)).toBe(false);
        trucks.add(po.id);
      }
      state = advanceWeek(state);
    }
    expect(jobs.size).toBeGreaterThan(8);
    expect(trucks.size).toBeGreaterThan(8);
  });
});

describe("the last week", () => {
  const lastWeek = (promisedDate: string): GameState => {
    const state = newGame(1);
    const card = {
      id: "SO-T",
      customer: "Test Customer",
      itemId: "city-bike" as const,
      quantity: 999,
      promisedDate,
      payout: 1000,
      rush: false
    };
    return {
      ...state,
      week: RUN_WEEKS - 1,
      orders: [card],
      newOrderIds: [],
      scenario: {
        ...state.scenario,
        salesOrders: [{ id: card.id, itemId: card.itemId, quantity: 999, promisedDate }]
      }
    };
  };

  it("counts a promise broken by one day when the run closes", () => {
    const after = advanceWeek(lastWeek(addDays(START_DAY, 6)));
    expect(after.phase).toBe("over");
    expect(after.history[0]!.cancelled).toEqual([{ orderId: "SO-T", customer: "Test Customer" }]);
    // very late, not lost: the smaller goodwill hit, and the penalty
    expect(after.goodwill).toBe(50 + GOODWILL.worstLate);
    expect(after.history[0]!.charges).toContainEqual({
      label: "Penalty: SO-T for Test Customer was still not shipped at the close",
      amount: -250
    });
    expect(after.history[0]!.headline).toMatch(/^The run closed with 1 promise unkept/);
  });

  it("leaves alone an order that is not due until after the run", () => {
    const after = advanceWeek(lastWeek(addDays(START_DAY, 7)));
    expect(after.phase).toBe("over");
    expect(after.history[0]!.cancelled).toEqual([]);
  });
});

describe("moves", () => {
  it("declines only an order that arrived this week", () => {
    const state = newGame(1);
    const id = state.newOrderIds[0]!;
    const declined = play(state, { type: "decline", orderId: id });
    expect(declined.orders.some((o) => o.id === id)).toBe(false);
    expect(declined.scenario.salesOrders.some((o) => o.id === id)).toBe(false);
    expect(declined.goodwill).toBe(50 + GOODWILL.declined);
    expect(applyMove(declined, { type: "decline", orderId: id }).refused).toBe(
      "Only an order that arrived this week can be declined."
    );
    const nextWeek = advanceWeek(state);
    const old = state.orders.find((o) => nextWeek.orders.some((n) => n.id === o.id));
    if (old) {
      expect(applyMove(nextWeek, { type: "decline", orderId: old.id }).refused).toBe(
        "Only an order that arrived this week can be declined."
      );
    }
  });

  it("refuses to release an order MRP does not plan", () => {
    const state = newGame(1);
    const result = applyMove(state, { type: "release", plannedOrderId: "nope" });
    expect(result.refused).toBe("That ticket is no longer there.");
    expect(result.state).toBe(state);
  });

  it("dates a released purchase order no sooner than the supplier's lead time", () => {
    let state = busyShop(1);
    for (const order of currentPlan(state)
      .items.flatMap((i) => i.plannedOrders)
      .filter((o) => o.type === "Buy")) {
      const before = state.scenario.purchaseOrders.length;
      state = play(state, { type: "release", plannedOrderId: order.id });
      const po = state.scenario.purchaseOrders[before];
      if (!po) continue;
      const lead = state.scenario.items.find((i) => i.id === po.itemId)!.leadTimeDays;
      expect(po.dueDate >= addDays(START_DAY, lead)).toBe(true);
    }
    expect(state.scenario.purchaseOrders.length).toBeGreaterThan(1);
  });

  it("removes a planned order from the plan once it is released", () => {
    const state = newGame(1);
    const order = currentPlan(state).items.flatMap((i) => i.plannedOrders)[0]!;
    const released = play(state, { type: "release", plannedOrderId: order.id });
    expect(
      applyMove(released, { type: "release", plannedOrderId: order.id }).refused ===
        "That ticket is no longer there." ||
        currentPlan(released)
          .items.flatMap((i) => i.plannedOrders)
          .reduce((sum, o) => sum + (o.itemId === order.itemId ? o.quantity : 0), 0) <
          currentPlan(state)
            .items.flatMap((i) => i.plannedOrders)
            .reduce((sum, o) => sum + (o.itemId === order.itemId ? o.quantity : 0), 0)
    ).toBe(true);
  });

  it("pulls a purchase order in a week, once, and undoes it for free", () => {
    let state = newGame(1);
    const late = { id: "PO-L", itemId: "tube", quantity: 12, dueDate: addDays(START_DAY, 20) };
    state = {
      ...state,
      scenario: {
        ...state.scenario,
        purchaseOrders: [...state.scenario.purchaseOrders, late]
      }
    };
    const pulled = play(state, { type: "expedite", poId: "PO-L" });
    expect(pulled.scenario.purchaseOrders.find((p) => p.id === "PO-L")?.dueDate).toBe(addDays(START_DAY, 13));
    expect(plannedCharges(pulled)).toContainEqual({
      label: "Sooner delivery of PO-L",
      amount: -EXPEDITE_FEE
    });
    const undone = play(pulled, { type: "expedite", poId: "PO-L" });
    expect(undone.scenario.purchaseOrders).toEqual(state.scenario.purchaseOrders);
    expect(plannedCharges(undone)).toEqual([]);
    // Next week the supplier will not do it again.
    const nextWeek = advanceWeek(pulled);
    expect(applyMove(nextWeek, { type: "expedite", poId: "PO-L" }).refused).toBe(
      "The supplier has already brought that truck in sooner once."
    );
  });

  it("refuses to pull in an order that already arrives tomorrow or sooner", () => {
    let state = newGame(1);
    state = {
      ...state,
      scenario: {
        ...state.scenario,
        purchaseOrders: [
          { id: "PO-T", itemId: "tube", quantity: 12, dueDate: addDays(START_DAY, 1) },
          { id: "PO-P", itemId: "tube", quantity: 12, dueDate: addDays(START_DAY, -5) }
        ]
      }
    };
    for (const poId of ["PO-T", "PO-P"]) {
      expect(applyMove(state, { type: "expedite", poId }).refused).toBe(
        "That order already arrives as soon as it can."
      );
    }
    expect(applyMove(state, { type: "expedite", poId: "PO-X" }).refused).toBe("That purchase order is not open.");
  });

  it("puts a rushed job first and takes the rush back", () => {
    let state = busyShop(1);
    for (const order of currentPlan(state)
      .items.flatMap((i) => i.plannedOrders)
      .filter((o) => o.type === "Make")) {
      state = play(state, { type: "release", plannedOrderId: order.id });
    }
    expect(state.scenario.jobs.length).toBeGreaterThan(1);
    const last = weekSchedule(state).jobs.at(-1)!.jobId;
    const rushed = play(state, { type: "rush", jobId: last });
    expect(weekSchedule(rushed).jobs[0]!.jobId).toBe(last);
    expect(plannedCharges(rushed)).toEqual([{ label: `${last} made ASAP`, amount: -RUSH_FEE }]);
    const undone = play(rushed, { type: "rush", jobId: last });
    expect(undone.scenario.jobs).toEqual(state.scenario.jobs);
    expect(plannedCharges(undone)).toEqual([]);
    // A rush paid for last week cannot be paid for again.
    const nextWeek = advanceWeek(rushed);
    if (nextWeek.scenario.jobs.some((j) => j.id === last)) {
      expect(applyMove(nextWeek, { type: "rush", jobId: last }).refused).toBe("That job is already ASAP.");
    }
    expect(applyMove(state, { type: "rush", jobId: "J-none" }).refused).toBe("That job is not on the floor.");
  });

  it("opens a station longer for one week only", () => {
    const state = newGame(1);
    const hours = (s: GameState, id: string) => {
      const schedule = weekSchedule(s);
      const end = schedule.now + 7 * 86_400_000;
      return (schedule.openHours[id] ?? [])
        .filter((o) => o.start < end)
        .reduce((sum, o) => sum + (Math.min(o.end, end) - o.start) / 3_600_000, 0);
    };
    expect(hours(state, "welder")).toBe(40);
    const saturday = play(state, { type: "overtime", stationId: "welder", shift: "saturday" });
    expect(hours(saturday, "welder")).toBe(48);
    expect(hours(saturday, "saw")).toBe(40);
    const evening = play(saturday, { type: "overtime", stationId: "welder", shift: "evening" });
    expect(hours(evening, "welder")).toBe(70);
    expect(plannedCharges(evening)).toEqual([{ label: "Evening shift, Welder", amount: -OVERTIME_FEE.evening }]);
    expect(hours(play(evening, { type: "overtime", stationId: "welder", shift: null }), "welder")).toBe(40);
    expect(hours(advanceWeek(evening), "welder")).toBe(40);
  });

  it("closes a broken station for its first days, and overtime still applies", () => {
    const state: GameState = {
      ...newGame(1),
      chaos: { type: "machine-down", stationId: "paint", days: 3 }
    };
    const open = (s: GameState) => weekScenario(s).workCenters.find((w) => w.id === "paint")!.shifts;
    expect(open(state).map((s) => s.dayOfWeek)).toEqual([4, 5]);
    const withSaturday = play(state, { type: "overtime", stationId: "paint", shift: "saturday" });
    expect(open(withSaturday).map((s) => s.dayOfWeek)).toEqual([4, 5, 6]);
    for (const id of STATIONS.filter((s) => s !== "paint")) {
      expect(weekScenario(state).workCenters.find((w) => w.id === id)!.shifts).toEqual([]);
    }
  });

  it("pays a call on the day in full, a day off by half, and nothing further off", () => {
    let state = newGame(1);
    const make = currentPlan(state)
      .items.flatMap((i) => i.plannedOrders)
      .find((o) => o.type === "Make")!;
    state = play(state, { type: "release", plannedOrderId: make.id });
    const jobId = state.scenario.jobs[0]!.id;
    const actual = weekSchedule(state).jobs[0]!.projectedFinishDay!;
    const bonus = (offset: number) =>
      advanceWeek(play(state, { type: "call", jobId, day: addDays(actual, offset) })).history[0]!.calls[0]!.bonus;
    expect([bonus(0), bonus(1), bonus(-1), bonus(2), bonus(-2)]).toEqual([40, 20, 20, 0, 0]);
    expect(applyMove(state, { type: "call", jobId: "J-none", day: actual }).refused).toBe(
      "That job is not on the floor."
    );
  });
});

describe("the crew", () => {
  const released = (seed: number) => {
    let state = busyShop(seed);
    for (let i = 0; i < 12; i++) {
      // Frames and boxes first: they are the jobs that reach the welder.
      const order = currentPlan(state)
        .items.flatMap((item) => item.plannedOrders)
        .sort(
          (a, b) =>
            Number(b.itemId === "frame" || b.itemId === "cargo-box") -
            Number(a.itemId === "frame" || a.itemId === "cargo-box")
        )[0];
      if (!order) break;
      state = applyMove(state, { type: "release", plannedOrderId: order.id }).state;
    }
    return state;
  };
  const minutes = (schedule: ReturnType<typeof weekSchedule>) =>
    schedule.operations
      .filter((op) => (op.start ?? Infinity) < schedule.now + 7 * DAY_MS)
      // Ends are cut at Sunday night: the game books only this week, and the weeks after it are planned again.
      .map((op) => [
        op.id,
        op.workCenterId,
        Math.round((op.start ?? 0) / 60_000),
        Math.round(Math.min(op.end ?? 0, schedule.now + 7 * DAY_MS) / 60_000)
      ]);
  const hoursOf = (state: GameState, stationId: string) => {
    const schedule = weekSchedule(state);
    return (staffedHours(state, schedule)[stationId] ?? [])
      .filter((open) => open.start < schedule.now + 7 * DAY_MS)
      .reduce((sum, open) => sum + (open.end - open.start) / HOUR_MS, 0);
  };

  it("everyone at home schedules the week as stations that need nobody would, overtime included", () => {
    for (const seed of [1, 7, 42]) {
      for (const shift of [null, "evening", "saturday"] as const) {
        const state = applyMove(released(seed), { type: "overtime", stationId: "welder", shift }).state;
        const base = weekScenario(state);
        const unattended = scheduleScenario({
          ...base,
          people: [],
          assignments: [],
          absences: [],
          requiresStaffing: false,
          processes: base.processes.map((process) => ({ ...process, requiresAbility: false }))
        });
        expect(minutes(weekSchedule(state)), `${seed} ${shift}`).toEqual(minutes(unattended));
      }
    }
  });

  it("refuses a station the person is not trained on, a day outside the week, and an unknown person", () => {
    const state = newGame(7);
    expect(applyMove(state, { type: "assign", personId: "asha", day: 0, stationId: "welder" }).refused).toBe(
      "Asha is not trained on the Welder."
    );
    for (const day of [-1, 5, 1.5, Number.NaN]) {
      expect(applyMove(state, { type: "assign", personId: "asha", day, stationId: "bench" }).refused).toBe(
        "The crew plan covers Monday to Friday."
      );
    }
    expect(applyMove(state, { type: "assign", personId: "zed" as "asha", day: 0, stationId: "saw" }).refused).toBe(
      "There is no such person."
    );
    expect(
      applyMove(state, { type: "assign", personId: "asha", day: 2, stationId: "bench" }).state.roster.asha
    ).toEqual(["saw", "saw", "bench", "saw", "saw"]);
  });

  it("a station with nobody at it has no hours that day and runs nothing", () => {
    const state = applyMove(released(7), { type: "assign", personId: "asha", day: "week", stationId: null }).state;
    expect(hoursOf(state, "saw")).toBe(0);
    expect(hoursOf(state, "welder")).toBe(40);
    const report = advanceWeek(state).history[0]!;
    expect(report.openHours.saw).toEqual([]);
    expect(report.slots.filter((slot) => slot.stationId === "saw")).toEqual([]);
    expect(report.crew.saw!.slice(0, 5)).toEqual([[], [], [], [], []]);
  });

  it("a second person at a station shares the labor: the step ends sooner, and the station they left stops", () => {
    const before = released(7);
    const after = applyMove(before, { type: "assign", personId: "chen", day: "week", stationId: "welder" }).state;
    const firstWeld = (state: GameState) =>
      weekSchedule(state)
        .operations.filter((op) => op.workCenterId === "welder" && op.start !== null)
        .sort((a, b) => a.start! - b.start!)[0];
    const solo = firstWeld(before);
    const team = firstWeld(after);
    expect(solo).toBeDefined();
    expect(team?.id).toBe(solo!.id);
    expect(team!.start).toBe(solo!.start);
    expect(team!.end!).toBeLessThan(solo!.end!);
    expect(solo!.operators).toEqual(["bruno"]);
    expect(team!.operators).toEqual(["bruno", "chen"]);
    // The welder is one machine: two people there do not add open hours.
    expect(hoursOf(after, "welder")).toBe(40);
    expect(hoursOf(after, "paint")).toBe(0);
  });

  it("a paid Saturday is worked by the station's Friday crew, and by nobody when Friday is empty", () => {
    const saturday = applyMove(released(7), { type: "overtime", stationId: "welder", shift: "saturday" }).state;
    expect(crewAt(saturday, "welder", 5)).toEqual(["bruno"]);
    expect(hoursOf(saturday, "welder")).toBe(48);
    const empty = applyMove(saturday, { type: "assign", personId: "bruno", day: 4, stationId: null }).state;
    expect(crewAt(empty, "welder", 5)).toEqual([]);
    expect(hoursOf(empty, "welder")).toBe(32);
  });

  it("a sick person leaves their station empty until someone trained covers it", () => {
    const sick: GameState = { ...released(7), chaos: { type: "out-sick", personId: "bruno", days: 2 } };
    expect(isAway(sick, "bruno", 1)).toBe(true);
    expect(isAway(sick, "bruno", 2)).toBe(false);
    expect(hoursOf(sick, "welder")).toBe(24);
    expect(applyMove(sick, { type: "assign", personId: "bruno", day: 0, stationId: "saw" }).refused).toBe(
      "Bruno is away that day."
    );
    const covered = applyMove(sick, { type: "assign", personId: "chen", day: 0, stationId: "welder" }).state;
    expect(hoursOf(covered, "welder")).toBe(32);
    expect(hoursOf(covered, "paint")).toBe(32);
    const report = advanceWeek(sick).history[0]!;
    expect(report.crew.welder!.slice(0, 3)).toEqual([[], [], ["Bruno"]]);
    expect(report.slots.every((slot) => slot.stationId !== "welder" || slot.start >= report.start + 2 * DAY_MS)).toBe(
      true
    );
  });

  it("names who worked each step, and keeps the crew plan for the next week", () => {
    const state = applyMove(released(7), { type: "assign", personId: "dara", day: 3, stationId: "paint" }).state;
    const next = advanceWeek(state);
    const report = next.history[0]!;
    expect(report.slots.length).toBeGreaterThan(0);
    for (const slot of report.slots) expect(slot.operators.length).toBeGreaterThan(0);
    expect(report.crew.paint![3]).toEqual(["Chen", "Dara"]);
    expect(report.crew.bench![3]).toEqual([]);
    expect(next.roster.dara).toEqual(["bench", "bench", "bench", "paint", "bench"]);
  });

  it("stops suggesting a part once a truck for it lands as soon as any new order could", () => {
    for (const seed of [7, 36, 101]) {
      let state = newGame(seed);
      const late = () =>
        currentPlan(state).items.flatMap((item) =>
          item.plannedOrders
            .filter((order) => {
              const lead = state.scenario.items.find((entry) => entry.id === item.itemId)?.leadTimeDays ?? 0;
              return order.type === "Buy" && order.dueDate < addDays(state.scenario.today, lead);
            })
            .map((order) => ({ order, itemId: item.itemId }))
        );
      // Ordering each part that cannot arrive in time must use the tickets up, not bring them back.
      for (let guard = 0; guard < 40 && late().length > 0; guard++) {
        const before = late().length;
        state = applyMove(state, { type: "release", plannedOrderId: late()[0]!.order.id }).state;
        expect(late().length).toBeLessThan(before);
      }
      expect(late()).toHaveLength(0);
    }
  });

  it("still suggests a part that a new order can land in time", () => {
    const state = busyShop(36);
    const plan = currentPlan(state).items.flatMap((item) => item.plannedOrders);
    expect(plan.some((order) => order.type === "Buy")).toBe(true);
    expect(plan.some((order) => order.type === "Make")).toBe(true);
  });
});

describe("deadline type and priority", () => {
  // Two jobs on the floor; the first in line is `front`, the second `back`.
  const two = () => {
    let state = newGame(7);
    for (let week = 0; week < 3 && state.scenario.jobs.length < 2; week++)
      state = releaseAllDue(week === 0 ? state : advanceWeek(state));
    const [front, back] = weekSchedule(state).jobs.map((job) => job.jobId);
    return { state, front: front!, back: back! };
  };
  const order = (state: GameState) => weekSchedule(state).jobs.map((job) => job.jobId);
  const set = (
    state: GameState,
    jobId: string,
    deadlineType: "ASAP" | "Hard Deadline" | "Soft Deadline" | "No Deadline"
  ) => applyMove(state, { type: "deadline", jobId, deadlineType });

  it("has two jobs to order", () => {
    expect(two().state.scenario.jobs.length).toBeGreaterThanOrEqual(2);
  });

  it("a soft deadline goes behind every hard deadline, whatever its due date", () => {
    const { state, front, back } = two();
    const after = set(state, front, "Soft Deadline").state;
    expect(order(after).indexOf(front)).toBeGreaterThan(order(after).indexOf(back));
    expect(weekSchedule(after).jobs.find((job) => job.jobId === front)!.decidedBy).toBe("deadlineType");
  });

  it("no deadline goes last and is never late", () => {
    const { state, front } = two();
    const after = set(state, front, "No Deadline").state;
    expect(order(after).at(-1)).toBe(front);
    expect(weekSchedule(after).jobs.find((job) => job.jobId === front)!.late).toBe(false);
  });

  it("ASAP goes first and costs the rush fee once; a different type in the same week gives it back", () => {
    const { state, back } = two();
    const asap = set(state, back, "ASAP").state;
    expect(order(asap)[0]).toBe(back);
    expect(plannedCharges(asap)).toEqual([{ label: `${back} made ASAP`, amount: -RUSH_FEE }]);
    expect(set(asap, back, "ASAP").refused).toBeDefined();
    const undone = set(asap, back, "Hard Deadline").state;
    expect(plannedCharges(undone)).toEqual([]);
    expect(order(undone)).toEqual(order(state));
  });

  it("gives no money back for a job made ASAP in an earlier week", () => {
    const { state, back } = two();
    const old = { ...set(state, back, "ASAP").state, rushedThisWeek: [] };
    const after = set(old, back, "Soft Deadline");
    expect(after.refused).toBeUndefined();
    expect(plannedCharges(after.state)).toEqual([]);
    expect(after.state.rushedThisWeek).toEqual([]);
  });

  it("refuses a job that is not there, and a type the job already has", () => {
    const { state, front } = two();
    expect(set(state, "nothing", "ASAP").refused).toBeDefined();
    expect(set(state, front, "Hard Deadline").refused).toBeDefined();
  });

  it("priority decides only between jobs level on deadline type and due date", () => {
    const { state, front, back } = two();
    // Not level: the due dates differ, so the priority number moves nothing.
    const jobs = state.scenario.jobs;
    const dueOf = (id: string) => jobs.find((job) => job.id === id)!.dueDate;
    const unlevel = applyMove(state, { type: "priority", jobId: back, priority: 1 }).state;
    if (dueOf(front) !== dueOf(back)) expect(order(unlevel)).toEqual(order(state));
    // Level: give both the same due date, and the lower number goes first.
    const level = {
      ...state,
      scenario: { ...state.scenario, jobs: jobs.map((job) => ({ ...job, dueDate: dueOf(front) })) }
    };
    const first = order(level)[0]!;
    const second = order(level)[1]!;
    const moved = applyMove(level, { type: "priority", jobId: second, priority: 1 }).state;
    expect(order(moved).indexOf(second)).toBeLessThan(order(moved).indexOf(first));
    expect(weekSchedule(moved).jobs.find((job) => job.jobId === first)!.decidedBy).toBe("priority");
  });

  describe("a job dropped on another", () => {
    /** A shop whose jobs are all level: same deadline type, same due day, priority 3. */
    const level = () => {
      const base = releaseAllDue(busyShop(7));
      const due = base.scenario.jobs[0]!.dueDate;
      const state: GameState = {
        ...base,
        scenario: {
          ...base.scenario,
          jobs: base.scenario.jobs.map((job) => ({
            ...job,
            dueDate: due,
            deadlineType: "Hard Deadline" as const,
            priority: 3
          }))
        }
      };
      return { state, queue: order(state) };
    };
    const drop = (state: GameState, moving: string, target: string) => {
      const result = placeJob(state, moving, target);
      if (!result || "refused" in result) throw new Error(result?.refused ?? "nothing to do");
      return { moves: result.moves, state: result.moves.reduce((at, move) => applyMove(at, move).state, state) };
    };

    it("has at least four level jobs", () => {
      expect(level().queue.length).toBeGreaterThanOrEqual(4);
    });

    it("goes just before it, and passes no job ahead of that one", () => {
      const { state, queue } = level();
      const [a, b, c, d] = queue as [string, string, string, string];
      // the last of the four onto the third: the first two keep their places
      expect(order(drop(state, d, c).state).slice(0, 4)).toEqual([a, b, d, c]);
      // onto the second: only the first stays ahead
      expect(order(drop(state, d, b).state).slice(0, 4)).toEqual([a, d, b, c]);
      // onto the first: one number on the moved job is enough
      const top = drop(state, d, a);
      expect(order(top.state).slice(0, 4)).toEqual([d, a, b, c]);
      expect(top.moves).toEqual([{ type: "priority", jobId: d, priority: 2 }]);
    });

    it("goes just after it when it was ahead of it", () => {
      const { state, queue } = level();
      const [a, b, c, d] = queue as [string, string, string, string];
      expect(order(drop(state, a, b).state).slice(0, 4)).toEqual([b, a, c, d]);
      expect(order(drop(state, a, c).state).slice(0, 4)).toEqual([b, c, a, d]);
    });

    it("keeps every job that was not between the two where it was", () => {
      const { state, queue } = level();
      for (const moving of queue.slice(0, 4))
        for (const target of queue.slice(0, 4)) {
          if (moving === target) continue;
          const after = order(drop(state, moving, target).state);
          const up = queue.indexOf(moving) > queue.indexOf(target);
          const wanted = queue.filter((id) => id !== moving);
          wanted.splice(wanted.indexOf(target) + (up ? 0 : 1), 0, moving);
          expect(after, `${moving} onto ${target}`).toEqual(wanted);
        }
    });

    it("dropped back the other way, gives the first order again", () => {
      const { state, queue } = level();
      const swapped = drop(state, queue[1]!, queue[0]!).state;
      expect(order(swapped).slice(0, 2)).toEqual([queue[1], queue[0]]);
      expect(order(drop(swapped, queue[1]!, queue[0]!).state)).toEqual(queue);
    });

    it("is refused between jobs that are not level, with the reason", () => {
      const { state, queue } = level();
      const other = applyMove(state, { type: "deadline", jobId: queue[0]!, deadlineType: "Soft Deadline" }).state;
      expect(placeJob(other, queue[0]!, queue[1]!)).toMatchObject({
        refused: expect.stringContaining("deadline type")
      });
      const later = {
        ...state,
        scenario: {
          ...state.scenario,
          jobs: state.scenario.jobs.map((job) =>
            job.id === queue[0] ? { ...job, dueDate: addDays(job.dueDate!, 1) } : job
          )
        }
      };
      expect(placeJob(later, queue[0]!, queue[1]!)).toMatchObject({
        refused: expect.stringContaining("not due the same day")
      });
      expect(placeJob(state, queue[0]!, queue[0]!)).toBeNull();
      expect(placeJob(state, "nothing", queue[0]!)).toBeNull();
    });

    it("is refused when no priority from 1 to 5 gives the place asked for", () => {
      const { state, queue } = level();
      const [a, b] = queue as [string, string];
      // every job at priority 1: nothing can go before the first
      const top = {
        ...state,
        scenario: { ...state.scenario, jobs: state.scenario.jobs.map((job) => ({ ...job, priority: 1 })) }
      };
      const result = placeJob(top, b, a);
      // the jobs behind can still step back, so the place is found by moving them
      if (result && "moves" in result)
        expect(order(result.moves.reduce((at, move) => applyMove(at, move).state, top)).slice(0, 2)).toEqual([b, a]);
      else expect(result).toMatchObject({ refused: expect.stringContaining("no priority") });
    });
  });

  it("starts a new job at priority 3, so it can move either way, and keeps priority between 1 and 5", () => {
    const { state, front } = two();
    expect(state.scenario.jobs.every((job) => job.priority === 3)).toBe(true);
    for (const priority of [0, 6, 2.5])
      expect(applyMove(state, { type: "priority", jobId: front, priority }).refused).toBeDefined();
    expect(applyMove(state, { type: "priority", jobId: front, priority: 3 }).refused).toBeDefined();
    expect(
      applyMove(state, { type: "priority", jobId: front, priority: 5 }).state.scenario.jobs.find(
        (job) => job.id === front
      )!.priority
    ).toBe(5);
  });
});

describe("an item's reorder rule", () => {
  const tickets = (state: GameState, itemId: string) =>
    (currentPlan(state).items.find((item) => item.itemId === itemId)?.plannedOrders ?? []).map(
      (order) => order.quantity
    );
  const policyOf = (state: GameState, itemId: string) =>
    state.scenario.items.find((item) => item.id === itemId)!.policy;
  const set = (state: GameState, itemId: string, change: ReorderChange) =>
    applyMove(state, { type: "policy", itemId, change });

  it("a fixed amount orders that amount every time", () => {
    const after = set(busyShop(7), "wheel", { reorderingPolicy: "Fixed Reorder Quantity" }).state;
    expect(policyOf(after, "wheel")).toMatchObject({ reorderPoint: 16, reorderQuantity: 16 });
    expect(tickets(after, "wheel").length).toBeGreaterThan(0);
    expect(new Set(tickets(after, "wheel"))).toEqual(new Set([16]));
  });

  it("a maximum makes fewer, bigger orders than ordering what is needed", () => {
    const before = busyShop(7);
    const after = set(before, "wheel", { reorderingPolicy: "Maximum Quantity" }).state;
    expect(policyOf(after, "wheel")).toMatchObject({ reorderPoint: 16, maximumInventoryQuantity: 32 });
    expect(tickets(after, "wheel").length).toBeLessThan(tickets(before, "wheel").length);
    expect(Math.max(...tickets(after, "wheel"))).toBeGreaterThan(Math.max(...tickets(before, "wheel")));
  });

  it("no tickets means Carbon writes none for the item, and still writes them for the others", () => {
    const before = busyShop(7);
    const after = set(before, "wheel", { reorderingPolicy: "Manual Reorder" }).state;
    expect(tickets(after, "wheel")).toEqual([]);
    expect(tickets(after, "tube")).toEqual(tickets(before, "tube"));
  });

  it("spare stock makes the first order bigger by the spare", () => {
    const before = busyShop(7);
    const after = set(before, "frame", { demandAccumulationSafetyStock: 8 }).state;
    expect(tickets(after, "frame")[0]).toBe(tickets(before, "frame")[0]! + 8);
  });

  it("sizes a new rule's first numbers to the supplier's pack, and keeps numbers the player already set", () => {
    // Steel tube comes in packs of 12; sheet metal has a smallest order of 6.
    expect(
      policyOf(set(busyShop(7), "tube", { reorderingPolicy: "Fixed Reorder Quantity" }).state, "tube")
    ).toMatchObject({ reorderPoint: 12, reorderQuantity: 12 });
    const own = set(busyShop(7), "tube", {
      reorderingPolicy: "Fixed Reorder Quantity",
      reorderPoint: 30,
      reorderQuantity: 24
    }).state;
    expect(policyOf(own, "tube")).toMatchObject({ reorderPoint: 30, reorderQuantity: 24 });
    const back = set(set(own, "tube", { reorderingPolicy: "Demand-Based Reorder" }).state, "tube", {
      reorderingPolicy: "Fixed Reorder Quantity"
    }).state;
    expect(policyOf(back, "tube")).toMatchObject({ reorderPoint: 30, reorderQuantity: 24 });
  });

  it("never touches the supplier's pack size or smallest order", () => {
    const after = set(busyShop(7), "wheel", { reorderingPolicy: "Maximum Quantity" }).state;
    expect(policyOf(after, "wheel")).toMatchObject({ orderMultiple: 4, minimumOrderQuantity: 8 });
  });

  it("refuses numbers a rule cannot work with, an unknown item or rule, and a change that changes nothing", () => {
    const state = busyShop(7);
    const fixed = set(state, "wheel", { reorderingPolicy: "Fixed Reorder Quantity" }).state;
    const max = set(state, "wheel", { reorderingPolicy: "Maximum Quantity" }).state;
    expect(set(fixed, "wheel", { reorderQuantity: 0 }).refused).toBeDefined();
    expect(set(max, "wheel", { maximumInventoryQuantity: 16 }).refused).toBeDefined();
    expect(set(max, "wheel", { reorderPoint: 32 }).refused).toBeDefined();
    for (const bad of [-1, 1.5, 501, Number.NaN])
      expect(set(state, "wheel", { demandAccumulationSafetyStock: bad }).refused, `${bad}`).toBeDefined();
    expect(set(state, "nothing", { reorderPoint: 4 }).refused).toBeDefined();
    expect(set(state, "wheel", { reorderingPolicy: "Whenever" as never }).refused).toBeDefined();
    expect(set(state, "wheel", { reorderingPolicy: "Demand-Based Reorder" }).refused).toBeDefined();
    expect(set(state, "wheel", {}).refused).toBeDefined();
  });

  it("a week still runs to its end under every rule", () => {
    for (const rule of ["Fixed Reorder Quantity", "Maximum Quantity", "Manual Reorder"] as const) {
      let state = busyShop(7);
      for (const item of state.scenario.items) state = set(state, item.id, { reorderingPolicy: rule }).state;
      const next = advanceWeek(releaseAllDue(state));
      expect(next.week, rule).toBe(1);
      expect(Number.isFinite(next.cash), rule).toBe(true);
    }
  });
});

describe("a second machine", () => {
  const rent = (state: GameState, stationId: "saw" | "welder" | "paint" | "bench" | null) =>
    applyMove(state, { type: "machine", stationId });
  const put = (
    state: GameState,
    personId: "asha" | "bruno" | "chen" | "dara",
    stationId: Parameters<typeof crewAt>[1] | null
  ) => applyMove(state, { type: "assign", personId, day: "week", stationId });
  const weldsAt = (state: GameState) => {
    const ops = weekSchedule(state).operations.filter((op) => op.processId === "welder" && op.start !== null);
    return {
      first: ops.filter((op) => op.workCenterId === "welder"),
      second: ops.filter((op) => op.workCenterId === "welder-2")
    };
  };
  // A workshop with several welds waiting.
  const shop = () => releaseAllDue(busyShop(7));

  it("makes nothing with nobody at it: the schedule is the same as without it", () => {
    const before = shop();
    const after = rent(before, "welder").state;
    expect(weldsAt(after).second).toEqual([]);
    expect(weekSchedule(after).jobs.map((job) => job.projectedFinishDay)).toEqual(
      weekSchedule(before).jobs.map((job) => job.projectedFinishDay)
    );
  });

  it("with a trained person at each, two welds run at the same time", () => {
    const state = put(rent(shop(), "welder").state, "chen", "welder-2").state;
    const { first, second } = weldsAt(state);
    expect(second.length).toBeGreaterThan(0);
    const overlap = first.some((a) => second.some((b) => a.start! < b.end! && b.start! < a.end!));
    expect(overlap).toBe(true);
    expect(second.every((op) => op.operators.join() === "chen")).toBe(true);
  });

  it("no machine runs two jobs at once, and nobody is in two places", () => {
    const state = put(rent(shop(), "welder").state, "chen", "welder-2").state;
    const ops = weekSchedule(state).operations.filter((op) => op.start !== null && op.workCenterId);
    for (const a of ops)
      for (const b of ops) {
        if (a.id >= b.id || !(a.start! < b.end! && b.start! < a.end!)) continue;
        expect(a.workCenterId, `${a.id} and ${b.id}`).not.toBe(b.workCenterId);
        expect(
          a.operators.filter((person) => b.operators.includes(person)),
          `${a.id} and ${b.id}`
        ).toEqual([]);
      }
  });

  it("at the saw, where the machine sets the pace, a second person changes nothing and a second saw does", () => {
    const base = shop();
    const cuts = (state: GameState) =>
      weekSchedule(state)
        .operations.filter((op) => op.processId === "saw" && op.end !== null)
        .map((op) => op.end!);
    const lastCut = (state: GameState) => Math.max(...cuts(state));
    expect(cuts(base).length).toBeGreaterThan(1);
    const together = put(base, "bruno", "saw").state;
    const apart = put(rent(base, "saw").state, "bruno", "saw-2").state;
    expect(lastCut(together)).toBe(lastCut(base));
    expect(lastCut(apart)).toBeLessThan(lastCut(base));
  });

  it("at the welder, which is hand work, a second person on the same machine does shorten a weld", () => {
    const base = shop();
    const firstWeld = (state: GameState) =>
      weekSchedule(state)
        .operations.filter((op) => op.workCenterId === "welder" && op.start !== null)
        .sort((a, b) => a.start! - b.start!)[0]!;
    const together = put(base, "chen", "welder").state;
    expect(firstWeld(together).end!).toBeLessThan(firstWeld(base).end!);
  });

  it("needs the same training as the first machine", () => {
    const state = rent(shop(), "welder").state;
    expect(put(state, "asha", "welder-2").refused).toContain("not trained");
    expect(put(state, "bruno", "welder-2").refused).toBeUndefined();
  });

  it("cannot be staffed when it is not there, or at another station's second machine", () => {
    expect(put(shop(), "chen", "welder-2").refused).toBeDefined();
    expect(put(rent(shop(), "welder").state, "chen", "paint-2").refused).toBeDefined();
  });

  it("costs its rent every week it stays, and nothing once it is sent back", () => {
    const state = rent(shop(), "welder").state;
    expect(plannedCharges(state)).toContainEqual({ label: "Rent, second Welder", amount: -200 });
    const next = advanceWeek(state);
    expect(next.secondMachine).toBe("welder");
    expect(next.history.at(-1)!.charges).toContainEqual({ label: "Rent, second Welder", amount: -200 });
    expect(plannedCharges(next)).toContainEqual({ label: "Rent, second Welder", amount: -200 });
    expect(plannedCharges(rent(next, null).state).some((charge) => charge.label.startsWith("Rent"))).toBe(false);
  });

  it("sends its person back to the first machine when it goes, or moves to another station", () => {
    const staffed = put(rent(shop(), "welder").state, "chen", "welder-2").state;
    expect(rent(staffed, null).state.roster.chen).toEqual(["welder", "welder", "welder", "welder", "welder"]);
    const moved = rent(staffed, "paint").state;
    expect(moved.secondMachine).toBe("paint");
    expect(moved.roster.chen).toEqual(["welder", "welder", "welder", "welder", "welder"]);
    expect(weekSchedule(moved).operations.some((op) => op.workCenterId === "welder-2")).toBe(false);
  });

  it("refuses a station that does not exist, a second one for the same station, and sending back nothing", () => {
    expect(rent(shop(), "lathe" as never).refused).toBeDefined();
    expect(rent(rent(shop(), "welder").state, "welder").refused).toBeDefined();
    expect(rent(shop(), null).refused).toBeDefined();
  });

  it("shows in the week's report under its own name, and the week runs to its end", () => {
    const state = put(rent(shop(), "welder").state, "chen", "welder-2").state;
    const next = advanceWeek(state);
    const report = next.history.at(-1)!;
    expect(report.slots.some((slot) => slot.stationId === "welder-2")).toBe(true);
    expect(report.crew["welder-2"]!.slice(0, 5)).toEqual([["Chen"], ["Chen"], ["Chen"], ["Chen"], ["Chen"]]);
    expect(report.openHours["welder-2"]!.length).toBe(5);
    expect(next.week).toBe(1);
  });

  it("a Saturday shift at the station opens both machines; a breakdown stops only the first", () => {
    const state = put(rent(shop(), "welder").state, "chen", "welder-2").state;
    const saturday = applyMove(state, { type: "overtime", stationId: "welder", shift: "saturday" }).state;
    expect(crewAt(saturday, "welder-2", 5)).toEqual(["chen"]);
    const down = { ...state, chaos: { type: "machine-down" as const, stationId: "welder" as const, days: 2 } };
    const open = weekSchedule(down).openHours;
    expect(open["welder-2"]!.filter((w) => w.start < weekSchedule(down).now + 2 * DAY_MS).length).toBe(2);
    expect(open.welder!.filter((w) => w.start < weekSchedule(down).now + 2 * DAY_MS).length).toBe(0);
  });
});

describe("training", () => {
  const train = (
    state: GameState,
    personId: "asha" | "bruno" | "chen" | "dara",
    stationId: "saw" | "welder" | "paint" | "bench"
  ) => applyMove(state, { type: "train", personId, stationId });
  const put = (
    state: GameState,
    personId: "asha" | "bruno" | "chen" | "dara",
    stationId: Parameters<typeof crewAt>[1] | null
  ) => applyMove(state, { type: "assign", personId, day: "week", stationId });
  const fee = { label: "Training, Chen on the Assembly Bench", amount: -TRAINING_FEE };

  it("a person in training cannot work the station this week, and can from next Monday", () => {
    const learning = train(releaseAllDue(busyShop(7)), "chen", "bench").state;
    expect(abilitiesOf(learning, "chen")).toEqual(["paint", "welder"]);
    expect(put(learning, "chen", "bench").refused).toBe("Chen is not trained on the Assembly Bench.");
    const next = advanceWeek(learning);
    expect(abilitiesOf(next, "chen")).toEqual(["paint", "welder", "bench"]);
    expect(next.learning).toEqual([]);
    expect(put(next, "chen", "bench").refused).toBeUndefined();
  });

  it("Carbon's scheduler gives the trained person work at the new station, and none before the training", () => {
    const alone = (state: GameState) => put(put(state, "dara", null).state, "asha", "saw").state;
    const benchWork = (state: GameState) =>
      weekSchedule(state).operations.filter(
        (op) => op.workCenterId === "bench" && op.start !== null && op.start < weekSchedule(state).now + 5 * DAY_MS
      );
    const next = releaseAllDue(advanceWeek(train(releaseAllDue(busyShop(7)), "chen", "bench").state));
    // With Dara off the floor the bench has nobody, so it makes nothing this week.
    expect(benchWork(alone(next))).toEqual([]);
    const staffed = put(alone(next), "chen", "bench").state;
    expect(benchWork(staffed).length).toBeGreaterThan(0);
    // A step that runs into next week is finished by the bench's usual crew; this week it is Chen's alone.
    const friday = weekSchedule(staffed).now + 5 * DAY_MS;
    expect(benchWork(staffed).every((op) => op.operators.includes("chen"))).toBe(true);
    expect(
      benchWork(staffed)
        .filter((op) => op.end! <= friday)
        .every((op) => op.operators.join() === "chen")
    ).toBe(true);
    // The same crew plan forced onto a run without the training gives Chen no bench work: the ability is what counts.
    const untrained = releaseAllDue(advanceWeek(releaseAllDue(busyShop(7))));
    const forced: GameState = {
      ...alone(untrained),
      roster: { ...alone(untrained).roster, chen: ["bench", "bench", "bench", "bench", "bench"] }
    };
    expect(benchWork(forced).some((op) => op.operators.includes("chen"))).toBe(false);
  });

  it("charges the fee once, in the week the training is paid for", () => {
    const learning = train(newGame(7), "chen", "bench").state;
    expect(plannedCharges(learning)).toEqual([fee]);
    const next = advanceWeek(learning);
    expect(next.history[0]!.charges.filter((charge) => charge.label.startsWith("Training"))).toEqual([fee]);
    expect(next.cash).toBe(advanceWeek(newGame(7)).cash - TRAINING_FEE);
    expect(plannedCharges(next)).toEqual([]);
    expect(advanceWeek(next).history[1]!.charges.some((charge) => charge.label.startsWith("Training"))).toBe(false);
  });

  it("refuses a station the person can already work, one they are already learning, and one they learned before", () => {
    const state = newGame(7);
    expect(train(state, "chen", "paint").refused).toBe("Chen is already trained on the Paint Booth.");
    expect(train(state, "chen", "welder").refused).toBe("Chen is already trained on the Welder.");
    const learning = train(state, "chen", "bench").state;
    expect(train(learning, "chen", "bench").refused).toBe("Chen is already learning the Assembly Bench.");
    expect(train(advanceWeek(learning), "chen", "bench").refused).toBe(
      "Chen is already trained on the Assembly Bench."
    );
    expect(applyMove(state, { type: "train", personId: "chen", stationId: "lathe" as never }).refused).toBe(
      "There is no such station."
    );
    expect(applyMove(state, { type: "train", personId: "eve" as never, stationId: "saw" }).refused).toBe(
      "There is no such person."
    );
    // Somebody else may learn the same station, and one person may learn two.
    expect(train(learning, "bruno", "bench").refused).toBeUndefined();
    expect(plannedCharges(train(learning, "chen", "saw").state)).toHaveLength(2);
  });

  it("keeps what was learned for the rest of the run, and adds to it", () => {
    let state = advanceWeek(train(newGame(7), "chen", "bench").state);
    state = advanceWeek(train(state, "chen", "saw").state);
    state = advanceWeek(state);
    expect(abilitiesOf(state, "chen")).toEqual(["paint", "welder", "bench", "saw"]);
    expect(abilitiesOf(state, "dara")).toEqual(["bench", "paint"]);
  });

  it("a second machine takes the same training as the first, learned or not", () => {
    const trained = advanceWeek(train(newGame(7), "chen", "bench").state);
    const rented = applyMove(trained, { type: "machine", stationId: "bench" }).state;
    expect(put(rented, "chen", "bench-2").refused).toBeUndefined();
    expect(put(rented, "bruno", "bench-2").refused).toBe("Bruno is not trained on the Assembly Bench.");
  });

  it("a run with no training is the run it was before: no new field appears in its state", () => {
    const next = advanceWeek(releaseAllDue(newGame(7)));
    expect("skills" in next).toBe(false);
    expect("learning" in next).toBe(false);
    expect(weekScenario(next).people).toBe(next.scenario.people);
  });
});

describe("a step the week ends on", () => {
  // Routing times are whole quarter hours. A step carried over must stay on them: a share of the pieces
  // that counted setup as work once left 2 hr 27 min of a 3 hr remainder, and clock times such as 11:58.
  it("leaves whole quarter hours for next week, and every step still ends on a quarter hour", () => {
    let carried = 0;
    for (let seed = 1; seed <= 6; seed++) {
      let state = newGame(seed);
      for (let week = 0; week < RUN_WEEKS && state.phase === "planning"; week++) {
        state = releaseAllDue(state);
        const before = weekSchedule(state);
        const next = advanceWeek(state);
        const report = next.history.at(-1)!;
        for (const slot of report.slots.filter((entry) => entry.finished)) {
          expect((slot.end / 60_000) % 15, `seed ${seed} week ${week} ${slot.operationId} ends on a quarter hour`).toBe(
            0
          );
        }
        if (next.phase === "planning") {
          const after = weekSchedule(next);
          for (const slot of report.slots.filter((entry) => !entry.finished)) {
            const was = before.operations.find((op) => op.id === slot.operationId)!;
            const now = after.operations.find((op) => op.id === slot.operationId);
            if (!now) continue;
            carried++;
            const label = `seed ${seed} week ${week} ${slot.operationId}`;
            expect(Math.abs(now.durationHours * 4 - Math.round(now.durationHours * 4)), label).toBeLessThan(1e-6);
            expect(now.durationHours, label).toBeLessThanOrEqual(was.durationHours + 1e-9);
          }
        }
        state = next;
      }
    }
    expect(carried).toBeGreaterThan(10);
  });
});
