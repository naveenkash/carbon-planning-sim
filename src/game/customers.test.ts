// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { type CustomerEvent, customerCard, moodOf, says, type Temper } from "./customers.ts";
import { CUSTOMERS } from "./deck.ts";
import { advanceWeek, newGame, releaseAllDue } from "./game.ts";
import type { GameState, WeekReport } from "./types.ts";

const EVENTS: CustomerEvent[] = ["order", "shipped", "late", "cancelled", "declined"];
const TEMPERS: Temper[] = ["easygoing", "steady", "strict"];

/** A state whose history holds only what happened to orders, week by week. */
const after = (...weeks: { shipped?: [string, number][]; cancelled?: string[] }[]): GameState => ({
  ...newGame(1),
  history: weeks.map(
    (week) =>
      ({
        shipped: (week.shipped ?? []).map(([customer, lateDays]) => ({ customer, lateDays })),
        cancelled: (week.cancelled ?? []).map((customer) => ({ customer }))
      }) as unknown as WeekReport
  )
});

describe("customerCard", () => {
  it("knows every customer the deck deals, each with its own colour and a short line about them", () => {
    const cards = CUSTOMERS.map((name) => customerCard(name));
    for (const card of cards) {
      expect(TEMPERS).toContain(card.temper);
      expect(card.about).not.toBe(customerCard("Somebody New").about);
      expect(card.about.length).toBeLessThanOrEqual(80);
      expect(card.initials).toMatch(/^[A-Z]{2}$/);
      expect(card.hue).toBeGreaterThanOrEqual(0);
      expect(card.hue).toBeLessThan(360);
    }
    expect(new Set(cards.map((card) => card.hue)).size).toBe(CUSTOMERS.length);
    expect(new Set(cards.map((card) => card.temper))).toEqual(new Set(TEMPERS));
    expect(customerCard("Pedal & Co").initials).toBe("PC");
    expect(customerCard("Two Rivers Tours").initials).toBe("TR");
  });

  it("every customer in a played run has a known card", () => {
    let state = newGame(36);
    const names = new Set<string>();
    while (state.phase === "planning") {
      for (const order of state.orders) names.add(order.customer);
      state = advanceWeek(releaseAllDue(state));
    }
    expect(names.size).toBeGreaterThan(3);
    for (const name of names) expect((CUSTOMERS as readonly string[]).includes(name)).toBe(true);
  });

  it("gives a name it does not know the same steady card every time", () => {
    const card = customerCard("Somebody New");
    expect(card).toEqual(customerCard("Somebody New"));
    expect(card.temper).toBe("steady");
    expect(card.initials).toBe("SN");
    expect(Number.isInteger(card.hue) && card.hue >= 0 && card.hue < 360).toBe(true);
    expect(customerCard("").initials).toBe("?");
    expect(customerCard("& Sons").initials).toBe("S");
  });
});

describe("moodOf", () => {
  const who = "Harbor Cycles";
  it("starts in the middle", () => {
    expect(moodOf(newGame(1), who)).toBe(3);
    expect(moodOf(after({ shipped: [["Loop Delivery", 0]] }), who)).toBe(3);
  });

  it("goes up one for an order on time, down one for a late one, down two for a lost one", () => {
    expect(moodOf(after({ shipped: [[who, 0]] }), who)).toBe(4);
    expect(moodOf(after({ shipped: [[who, 1]] }), who)).toBe(2);
    expect(moodOf(after({ cancelled: [who] }), who)).toBe(1);
    expect(moodOf(after({ shipped: [[who, 0]] }, { shipped: [[who, 3]], cancelled: [who] }), who)).toBe(1);
  });

  it("stays between 0 and 5, and a full mood does not bank extra good weeks", () => {
    const happy = Array.from({ length: 6 }, () => ({ shipped: [[who, 0]] as [string, number][] }));
    expect(moodOf(after(...happy), who)).toBe(5);
    expect(moodOf(after(...happy, { shipped: [[who, 2]] }), who)).toBe(4);
    expect(moodOf(after({ cancelled: [who] }, { cancelled: [who] }, { cancelled: [who] }), who)).toBe(0);
    expect(moodOf(after({ cancelled: [who, who] }, { shipped: [[who, 0]] }), who)).toBe(1);
  });

  it("reads a real run, and changes nothing in it", () => {
    let state = newGame(7);
    while (state.phase === "planning") state = advanceWeek(releaseAllDue(state));
    const copy = structuredClone(state);
    for (const name of CUSTOMERS) {
      const mood = moodOf(state, name);
      expect(mood).toBeGreaterThanOrEqual(0);
      expect(mood).toBeLessThanOrEqual(5);
    }
    expect(state).toEqual(copy);
  });
});

describe("says", () => {
  const detail = { quantity: 3, item: "City Bike", day: "Fri 22 Jan", lateDays: 2 };

  it("gives every customer a line for every event, the same one each time", () => {
    for (const name of [...CUSTOMERS, "Somebody New"]) {
      for (const event of EVENTS) {
        for (const given of [detail, {}, { quantity: 1, item: "Cargo Bike" }, { lateDays: 1 }, { item: "Cargo Box" }]) {
          const line = says(name, event, given);
          expect(line.length).toBeGreaterThan(5);
          expect(line.length).toBeLessThanOrEqual(90);
          expect(line).not.toMatch(/undefined|NaN|\$\{|  /);
          expect(line[0]).toBe(line[0]!.toUpperCase());
          expect(says(name, event, { ...given })).toBe(line);
        }
      }
    }
  });

  it("uses what it is told about the order", () => {
    expect(says("Loop Delivery", "order", detail)).toContain("3 City Bikes");
    expect(says("Loop Delivery", "order", detail)).toContain("by Fri 22 Jan");
    expect(says("Pedal & Co", "order", { quantity: 1, item: "Cargo Bike", day: "Fri 22 Jan" })).toContain(
      "1 Cargo Bike"
    );
    expect(says("Pedal & Co", "order", { quantity: 1, item: "Cargo Bike", day: "Fri 22 Jan" })).not.toContain("Bikes");
    expect(
      [0, 1, 2, 3]
        .map((quantity) => says("Campus Bikes", "late", { quantity, lateDays: 2 }))
        .some((line) => line.includes("2 days late"))
    ).toBe(true);
    expect(
      [0, 1, 2, 3]
        .map((quantity) => says("Campus Bikes", "late", { quantity, lateDays: 1 }))
        .some((line) => line.includes("1 day late"))
    ).toBe(true);
  });

  it("sounds different for an easygoing, a steady and a strict customer", () => {
    for (const event of EVENTS) {
      const lines = ["Harbor Cycles", "Campus Bikes", "Loop Delivery"].map((name) => says(name, event, detail));
      expect(new Set(lines).size).toBe(3);
    }
  });
});
