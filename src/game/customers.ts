// SPDX-License-Identifier: AGPL-3.0-only
// Customers with a character: who they are, how they feel, and what they say.
// All of it is for show. Payouts, goodwill and the orders the deck deals are
// decided elsewhere and do not read anything in this file.
import { CUSTOMERS } from "./deck.ts";
import type { GameState } from "./types.ts";
import { count, plural } from "./words.ts";

export type Temper = "easygoing" | "steady" | "strict";
export type CustomerCard = { name: string; temper: Temper; about: string; hue: number; initials: string };

type Known = (typeof CUSTOMERS)[number];

const CARDS: Record<Known, { temper: Temper; about: string; hue: number }> = {
  "Pedal & Co": {
    temper: "steady",
    about: "A bike shop on a busy street. Sells what you send the same week.",
    hue: 12
  },
  "Northside Couriers": {
    temper: "strict",
    about: "Riders who carry parcels all day. A late bike is a round nobody rides.",
    hue: 205
  },
  "Greenway Rentals": { temper: "easygoing", about: "Rents bikes to visitors. Forgives a day, not a week.", hue: 140 },
  "Loop Delivery": { temper: "strict", about: "Runs cargo bikes on a timetable. Plans to the day.", hue: 265 },
  "Harbor Cycles": { temper: "easygoing", about: "A small shop by the water. Happy to wait a little.", hue: 185 },
  "Campus Bikes": { temper: "steady", about: "Sells to students. Busiest when term starts.", hue: 40 },
  "Two Rivers Tours": { temper: "steady", about: "Leads group rides. Needs its bikes before each tour.", hue: 330 }
};

/** A small, stable number from a string. */
function hash(text: string): number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

const initialsOf = (name: string) =>
  name
    .split(/\s+/)
    .filter((word) => /^[A-Za-z0-9]/.test(word))
    .slice(0, 2)
    .map((word) => word[0]!.toUpperCase())
    .join("") || "?";

/** Who a customer is. A name the deck does not know still gets the same card every time. */
export function customerCard(name: string): CustomerCard {
  const known = (CARDS as Record<string, (typeof CARDS)[Known] | undefined>)[name];
  if (known) return { name, ...known, initials: initialsOf(name) };
  return {
    name,
    temper: "steady",
    about: "A new customer. Nobody knows them yet.",
    hue: hash(name) % 360,
    initials: initialsOf(name)
  };
}

export const MOOD_START = 3;
export const MOOD_MAX = 5;

/**
 * How a customer feels about the shop, 0 to 5. It starts at 3 and follows the
 * weeks played: an order shipped on time is +1, shipped late −1, lost −2.
 * It is worked out from the history each time and changes no rule.
 */
export function moodOf(state: GameState, name: string): number {
  let mood = MOOD_START;
  const step = (by: number) => {
    mood = Math.max(0, Math.min(MOOD_MAX, mood + by));
  };
  for (const report of state.history) {
    for (const order of report.shipped) if (order.customer === name) step(order.lateDays === 0 ? 1 : -1);
    for (const order of report.cancelled) if (order.customer === name) step(-2);
  }
  return mood;
}

export type CustomerEvent = "order" | "shipped" | "late" | "cancelled" | "declined";
type Detail = { quantity?: number; item?: string; day?: string; lateDays?: number };

/** What each kind of customer says. Each line is a function of what the caller knows about the order. */
const LINES: Record<Temper, Record<CustomerEvent, ((d: Said) => string)[]>> = {
  easygoing: {
    order: [
      (d) => `Hi! Could we have ${d.what} ${d.by}? Thank you!`,
      (d) => `We could use ${d.what} ${d.by}. No hurry before then.`
    ],
    shipped: [
      (d) => `${d.They} arrived. Thank you, just what we needed!`,
      () => "Right on time. You are a pleasure to work with."
    ],
    late: [
      (d) => `${d.They} came ${d.late}. It happens. Thanks for getting there.`,
      (d) => `${d.Late}, but we managed.`
    ],
    cancelled: [
      () => "We waited as long as we could. We had to buy somewhere else.",
      () => "Sorry, we could not wait any longer."
    ],
    declined: [() => "No problem. Maybe next time!", () => "That is fine. We will ask again another week."]
  },
  steady: {
    order: [
      (d) => `We would like ${d.what}, please. We need ${d.them} ${d.by}.`,
      (d) => `An order for you: ${d.what}, ${d.by}.`
    ],
    shipped: [(d) => `${d.They} arrived on time. Thank you.`, () => "Delivered as promised. Good work."],
    late: [
      (d) => `${d.They} came ${d.late}. Please keep the date next time.`,
      (d) => `That was ${d.late}. We paid less for it.`
    ],
    cancelled: [
      () => "This took too long. We have cancelled the order.",
      () => "We cannot wait more than two weeks. The order is cancelled."
    ],
    declined: [() => "A pity. We will try you again.", () => "Understood. We had hoped you could take it."]
  },
  strict: {
    order: [(d) => `We need ${d.what} ${d.by}. Not a day later.`, (d) => `${d.What}, ${d.by}. We count on it.`],
    shipped: [(d) => `${d.They} arrived on the day. That is what we pay for.`, () => "On time. Good."],
    late: [(d) => `${d.They} came ${d.late}. Our plan slipped with it.`, (d) => `${d.Late}. A date is a promise.`],
    cancelled: [
      () => "You missed the date by two weeks. We have cancelled.",
      () => "We cannot run on promises. The order is cancelled."
    ],
    declined: [() => "Then we will ask someone who can.", () => "We will remember that you said no."]
  }
};

type Said = { what: string; What: string; They: string; them: string; by: string; late: string; Late: string };
const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/**
 * One short line in the customer's own voice. The same name, event and detail
 * always give the same line.
 */
export function says(name: string, event: CustomerEvent, detail: Detail): string {
  const { temper } = customerCard(name);
  const one = detail.quantity === 1;
  const what =
    detail.item && detail.quantity !== undefined
      ? count(detail.quantity, detail.item)
      : detail.item
        ? `some ${plural(detail.item, 2)}`
        : detail.quantity !== undefined
          ? `${detail.quantity} ${one ? "bike" : "bikes"}`
          : "some bikes";
  const late =
    detail.lateDays === undefined ? "late" : `${detail.lateDays} ${detail.lateDays === 1 ? "day" : "days"} late`;
  const said: Said = {
    what,
    What: capital(what),
    They: one ? "It" : "They",
    them: one ? "it" : "them",
    by: detail.day ? `by ${detail.day}` : "soon",
    late,
    Late: capital(late)
  };
  const lines = LINES[temper][event];
  const line = lines[hash(`${name}|${event}|${detail.quantity ?? ""}|${detail.day ?? ""}`) % lines.length]!;
  // A line that opens with the date starts with a capital.
  return capital(line(said));
}
