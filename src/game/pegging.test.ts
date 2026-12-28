// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { busyShop } from "./busy-shop.ts";
import { advanceWeek, applyMove, currentPlan, newGame, releaseAllDue } from "./game.ts";
import { jobIdsForItem, orderIdsOf, ticketsFor } from "./pegging.ts";
import type { GameState } from "./types.ts";

const tickets = (state: GameState) => currentPlan(state).items.flatMap((item) => item.plannedOrders);
const sum = (list: { quantity: number }[]) => list.reduce((total, entry) => total + entry.quantity, 0);

describe("ticketsFor", () => {
  it("says the first week's one ticket is for the one order, in full", () => {
    for (const seed of [1, 7, 36, 99, 5]) {
      const state = newGame(seed);
      const order = state.orders[0]!;
      const ticket = tickets(state)[0]!;
      expect(ticketsFor(state, currentPlan(state)).get(ticket.id)).toEqual([
        { type: "order", orderId: order.id, customer: order.customer, quantity: order.quantity }
      ]);
    }
  });

  it("accounts for every unit of every ticket, never more and never less, however far the run has gone", () => {
    for (const seed of [1, 7, 36]) {
      for (const step of [advanceWeek, (state: GameState) => advanceWeek(releaseAllDue(state))]) {
        let state = newGame(seed);
        for (let week = 0; week < 6 && state.phase === "planning"; week++) {
          const plan = currentPlan(state);
          const pegs = ticketsFor(state, plan);
          for (const ticket of tickets(state)) {
            const sources = pegs.get(ticket.id);
            expect(sources, `${seed} week ${week} ${ticket.id}`).toBeDefined();
            expect(sum(sources!)).toBeCloseTo(ticket.quantity, 6);
            expect(sources!.every((source) => source.quantity > 0)).toBe(true);
          }
          state = step(state);
        }
      }
    }
  });

  it("gives an order's units to stock first, so a ticket is for only what the shelf cannot cover", () => {
    const base = newGame(1);
    const order = base.orders[0]!;
    const state: GameState = {
      ...base,
      scenario: {
        ...base.scenario,
        items: base.scenario.items.map((item) =>
          item.id === order.itemId ? { ...item, onHand: order.quantity - 1 } : item
        )
      }
    };
    const ticket = tickets(state).find((entry) => entry.itemId === order.itemId)!;
    expect(ticketsFor(state, currentPlan(state)).get(ticket.id)).toEqual([
      { type: "order", orderId: order.id, customer: order.customer, quantity: 1 }
    ]);
  });

  it("traces a part's ticket to the ticket it feeds and on to that ticket's customers", () => {
    const state = busyShop(7);
    const plan = currentPlan(state);
    const pegs = ticketsFor(state, plan);
    const known = new Set(state.orders.map((order) => order.id));
    const fed = tickets(state)
      .filter((ticket) => ticket.itemId === "frame")
      .flatMap((ticket) => pegs.get(ticket.id)!)
      .filter((source) => source.type === "ticket");
    expect(fed.length).toBeGreaterThan(0);
    for (const source of fed) {
      if (source.type !== "ticket") continue;
      const parent = tickets(state).find((ticket) => ticket.id === source.ticketId)!;
      expect(["city-bike", "cargo-bike"]).toContain(parent.itemId);
      expect(source.orderIds).toEqual(orderIdsOf(pegs.get(parent.id)!));
      expect(source.orderIds.every((id) => known.has(id))).toBe(true);
    }
  });

  it("says a part is for a job on the floor once its ticket has been started", () => {
    let state = busyShop(7);
    const bike = tickets(state).find((ticket) => ticket.type === "Make" && ticket.itemId === "city-bike")!;
    state = applyMove(state, { type: "release", plannedOrderId: bike.id }).state;
    const job = state.scenario.jobs.at(-1)!;
    const pegs = ticketsFor(state, currentPlan(state));
    const forJob = tickets(state)
      .flatMap((ticket) => (pegs.get(ticket.id) ?? []).map((source) => ({ ticket, source })))
      .filter(({ source }) => source.type === "job" && source.jobId === job.id);
    expect(forJob.length).toBeGreaterThan(0);
    expect(forJob.every(({ ticket }) => ["frame", "wheel"].includes(ticket.itemId))).toBe(true);
  });

  it("calls what a pack size adds on top extra, not anybody's order", () => {
    const state = busyShop(7);
    const pegs = ticketsFor(state, currentPlan(state));
    const tube = tickets(state).filter((ticket) => ticket.itemId === "tube");
    expect(tube.length).toBeGreaterThan(0);
    // Tube comes in packs of 12. A later need uses up what an earlier pack left, so only the last ticket has any to spare.
    const byDay = [...tube].sort((a, b) => a.dueDate.localeCompare(b.dueDate));
    const spare = (id: string) => sum(pegs.get(id)!.filter((source) => source.type === "extra"));
    for (const ticket of byDay.slice(0, -1)) expect(spare(ticket.id)).toBe(0);
    expect(spare(byDay.at(-1)!.id)).toBeLessThan(12);
  });
});

describe("jobIdsForItem", () => {
  const state = releaseAllDue(busyShop(7));
  const itemOf = (jobId: string) => state.scenario.jobs.find((job) => job.id === jobId)!.itemId;

  it("finds the jobs that make an order's product and the parts the shop makes for it", () => {
    const items = new Set(jobIdsForItem(state, "city-bike").map(itemOf));
    expect(items.has("city-bike")).toBe(true);
    expect(items.has("frame")).toBe(true);
  });

  it("leaves out jobs for another product and for parts only that product uses", () => {
    const items = new Set(jobIdsForItem(state, "city-bike").map(itemOf));
    expect(items.has("cargo-bike")).toBe(false);
    expect(items.has("cargo-box")).toBe(false);
    expect(new Set(jobIdsForItem(state, "cargo-bike").map(itemOf)).has("cargo-box")).toBe(true);
  });

  it("finds nothing for an item nobody makes, or one that does not exist", () => {
    expect(jobIdsForItem(state, "wheel")).toEqual([]);
    expect(jobIdsForItem(state, "no-such-item")).toEqual([]);
  });
});
