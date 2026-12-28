// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { busyShop } from "./busy-shop.ts";
import { applyMove, currentPlan, newGame } from "./game.ts";
import { product, stockLines, ticketParts } from "./stock.ts";
import type { GameState } from "./types.ts";

const line = (state: GameState, itemId: string) =>
  stockLines(state, currentPlan(state)).find((entry) => entry.itemId === itemId)!;

/** Releases the first ticket of a type for an item, if MRP has one. */
function release(state: GameState, type: "Make" | "Buy", itemId?: string) {
  const order = currentPlan(state)
    .items.flatMap((item) => item.plannedOrders)
    .find((entry) => entry.type === type && (itemId === undefined || entry.itemId === itemId));
  if (!order) throw new Error(`MRP has no ${type} ticket${itemId ? ` for ${itemId}` : ""}`);
  return { order, state: applyMove(state, { type: "release", plannedOrderId: order.id }).state };
}

describe("the stock page", () => {
  it("lists what the shop sells first, then what it makes, then what it buys", () => {
    const state = newGame(36);
    expect(stockLines(state, currentPlan(state)).map((entry) => entry.group)).toEqual([
      "sell",
      "sell",
      "make",
      "make",
      "buy",
      "buy",
      "buy"
    ]);
  });

  it("counts customer orders as what a bike is needed for", () => {
    const state = newGame(36);
    const ordered = state.orders
      .filter((order) => order.itemId === "city-bike")
      .reduce((sum, order) => sum + order.quantity, 0);
    expect(line(state, "city-bike").needed).toBe(ordered);
  });

  it("counts every open job as still needing all of its parts", () => {
    const state = newGame(36);
    const { items, jobs } = state.scenario;
    for (const id of ["frame", "cargo-box", "wheel", "tube", "sheet"]) {
      const used = jobs.reduce((sum, job) => {
        const perUnit =
          items.find((item) => item.id === job.itemId)?.bom.find((part) => part.itemId === id)?.quantity ?? 0;
        return sum + perUnit * job.quantity;
      }, 0);
      expect(line(state, id).needed).toBe(used);
    }
  });

  it("needs nothing as parts in a shop with no jobs", () => {
    const state = newGame(36);
    const idle = { ...state, scenario: { ...state.scenario, jobs: [] } };
    for (const id of ["frame", "cargo-box", "wheel", "tube", "sheet"]) expect(line(idle, id).needed).toBe(0);
  });

  it("counts the truck that is already on the road, and the day it lands", () => {
    const wheel = line(busyShop(36), "wheel");
    expect(wheel.coming).toBe(8);
    expect(wheel.nextArrival).toBe("2027-01-07");
  });

  it("a started job needs its parts and shows as stock on the way", () => {
    const before = newGame(36);
    const { order, state } = release(before, "Make");
    expect(line(state, order.itemId).coming).toBe(line(before, order.itemId).coming + order.quantity);
    for (const part of ticketParts(before, order)) {
      expect(line(state, part.itemId).needed).toBe(line(before, part.itemId).needed + part.needed);
    }
  });

  it("an ordered truck adds to what is coming and takes the ticket off the suggested count", () => {
    const before = busyShop(36);
    const { order, state } = release(before, "Buy");
    expect(line(state, order.itemId).coming).toBe(line(before, order.itemId).coming + order.quantity);
    expect(line(state, order.itemId).suggested).toBeLessThan(line(before, order.itemId).suggested);
  });

  it("is short only by what the shelf and the open orders do not cover", () => {
    const state = newGame(36);
    for (const entry of stockLines(state, currentPlan(state))) {
      expect(entry.short).toBe(Math.max(0, entry.needed - entry.onHand - entry.coming));
    }
  });

  it("adds up only the tickets due this week", () => {
    const state = newGame(36);
    const lastDay = "2027-01-10";
    for (const item of currentPlan(state).items) {
      const due = item.plannedOrders
        .filter((order) => order.releaseDate <= lastDay)
        .reduce((sum, order) => sum + order.quantity, 0);
      expect(line(state, item.itemId).suggested).toBe(due);
    }
  });
});

describe("a product page", () => {
  const city = product(newGame(36), "city-bike")!;
  const cargo = product(newGame(36), "cargo-bike")!;

  it("adds the hours of the made parts to the product's own", () => {
    // Assemble 3.5, and one frame: cut 1, weld 3.25, paint 1.5.
    expect(city.workHours).toBe(9.25);
    // Assemble 6, a frame 5.75, a cargo box 1.5 + 4.5 + 2.
    expect(cargo.workHours).toBe(19.75);
  });

  it("splits those hours by station, in the order of the workshop", () => {
    expect(cargo.byStation).toEqual([
      { station: "Saw", hours: 2.5 },
      { station: "Welder", hours: 7.75 },
      { station: "Paint Booth", hours: 3.5 },
      { station: "Assembly Bench", hours: 6 }
    ]);
  });

  it("counts setup once for each made item that has it", () => {
    expect(city.setupHours).toBe(2);
    expect(cargo.setupHours).toBe(4);
  });

  it("multiplies quantities down the tree", () => {
    const frame = city.tree.children.find((node) => node.itemId === "frame")!;
    expect(frame.children).toMatchObject([{ itemId: "tube", quantity: 4, source: "Buy" }]);
    expect(city.tree.children.find((node) => node.itemId === "wheel")!.quantity).toBe(2);
  });

  it("prices only the parts that are bought", () => {
    // 4 tubes at 6 and 2 wheels at 28.
    expect(city.boughtCost).toBe(80);
    // The same, and 2 sheets at 22.
    expect(cargo.boughtCost).toBe(124);
  });

  it("follows the slowest part for the wait from an empty shelf", () => {
    expect(city.chain.map((link) => link.name)).toEqual(["Steel Tube", "Frame", "City Bike"]);
    // Sheet metal takes 14 days, so the cargo box is the slow branch.
    expect(cargo.chain).toEqual([
      { name: "Sheet Metal", days: 14, source: "Buy" },
      { name: "Cargo Box", days: 7, source: "Make" },
      { name: "Cargo Bike", days: 7, source: "Make" }
    ]);
  });

  it("has no page for an item that does not exist", () => {
    expect(product(newGame(36), "unicycle")).toBeNull();
  });
});

describe("a ticket's parts", () => {
  it("multiplies each part by the job's quantity and reads the shelf", () => {
    const state = newGame(36);
    const onHand = state.scenario.items.find((item) => item.id === "tube")!.onHand;
    expect(ticketParts(state, { itemId: "frame", quantity: 5, scrapQuantity: 0 })).toEqual([
      { itemId: "tube", name: "Steel Tube", needed: 20, onHand }
    ]);
    expect(ticketParts(state, { itemId: "frame", quantity: 5, scrapQuantity: 1 })[0]!.needed).toBe(24);
  });

  it("is empty for a bought item", () => {
    expect(ticketParts(newGame(36), { itemId: "wheel", quantity: 8, scrapQuantity: 0 })).toEqual([]);
  });
});

describe("the time each item of a product takes", () => {
  const city = product(newGame(36), "city-bike")!;
  const cargo = product(newGame(36), "cargo-bike")!;
  const time = (page: typeof city, itemId: string) => page.times.find((entry) => entry.itemId === itemId)!;

  it("lists every item of the bill of material once, the product first", () => {
    expect(city.times.map((entry) => entry.itemId)).toEqual(["city-bike", "frame", "tube", "wheel"]);
    expect(cargo.times.map((entry) => entry.itemId)).toEqual([
      "cargo-bike",
      "frame",
      "tube",
      "cargo-box",
      "sheet",
      "wheel"
    ]);
  });

  it("gives a bought part its delivery days and no work, and a made item its hours and no days", () => {
    expect(time(city, "wheel")).toMatchObject({ days: 7, hours: 0 });
    expect(time(cargo, "sheet")).toMatchObject({ days: 14, hours: 0 });
    expect(time(city, "frame")).toMatchObject({ days: 0, hours: 5.75 });
    expect(time(city, "city-bike")).toMatchObject({ days: 0, hours: 3.5 });
  });

  it("adds up to the totals on the page: the hours match the work in one, the days are a plain sum", () => {
    for (const page of [city, cargo]) {
      expect(page.times.reduce((sum, entry) => sum + entry.hours, 0)).toBe(page.workHours);
      expect(page.times.reduce((sum, entry) => sum + entry.days, 0)).toBe(page.boughtDays);
    }
    expect(city.boughtDays).toBe(14);
    expect(cargo.boughtDays).toBe(28);
  });
});
