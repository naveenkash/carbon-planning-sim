// SPDX-License-Identifier: AGPL-3.0-only
import { addDays } from "./dates.ts";
import { next, nextInt, pick, type Rng } from "./rng.ts";
import type { Chaos, GameState, OrderCard } from "./types.ts";
import { CREW, STATIONS, UNIT_VALUE } from "./world.ts";

/** Every customer the deck deals orders from. */
export const CUSTOMERS = [
  "Pedal & Co",
  "Northside Couriers",
  "Greenway Rentals",
  "Loop Delivery",
  "Harbor Cycles",
  "Campus Bikes",
  "Two Rivers Tours"
] as const;

/** The Friday of the week that starts `weeksAhead` weeks after `monday`. */
const friday = (monday: string, weeksAhead: number) =>
  addDays(monday, weeksAhead * 7 + 4);

function orderCard(
  r: Rng,
  monday: string,
  number: number,
  rush: boolean,
  relaxed = false
): [OrderCard, Rng] {
  let roll: number;
  let customer: string;
  [roll, r] = next(r);
  const itemId = roll < 0.62 ? "city-bike" : "cargo-bike";
  [customer, r] = pick(r, CUSTOMERS);
  let quantity: number;
  [quantity, r] = nextInt(r, itemId === "city-bike" ? 2 : 1, rush ? 2 : itemId === "city-bike" ? 5 : 3);
  let weeksAhead = 0;
  if (!rush) [weeksAhead, r] = nextInt(r, 1, 2);
  // An order in the opening weeks leaves two weeks, so its ticket is not late the day it arrives.
  if (relaxed) weeksAhead = 2;
  // A customer pays more to be served sooner.
  const urgency = rush ? 1.6 : weeksAhead === 1 ? 1.25 : weeksAhead === 2 ? 1.1 : 1;
  return [
    {
      id: `SO-${number}`,
      customer,
      itemId,
      quantity,
      promisedDate: friday(monday, weeksAhead),
      payout: Math.round((UNIT_VALUE[itemId] ?? 0) * quantity * urgency),
      rush
    },
    r
  ];
}

/** How many orders arrive in each of the first weeks, before the run deals its usual number. */
export const OPENING_ORDERS: readonly number[] = [1, 2, 3];

export type Draw = {
  rng: Rng;
  orders: OrderCard[];
  chaos: Chaos | null;
  nextOrderNumber: number;
};

/**
 * What arrives on a Monday: one customer order at first, more as the weeks go by, and from the second
 * week on sometimes a piece of bad luck. Reads only the stream it is given,
 * so the same seed deals the same run.
 */
export function draw(
  state: Pick<GameState, "rng" | "week" | "scenario" | "nextOrderNumber">
): Draw {
  let r = state.rng;
  const monday = state.scenario.today;
  let number = state.nextOrderNumber;
  const orders: OrderCard[] = [];
  let count: number;
  // Business picks up as the run goes on; the forecast does not know that.
  const busier = Math.min(2, Math.floor(state.week / 3));
  [count, r] = nextInt(r, 2 + busier, 4 + busier);
  // The run opens with one order, then two, then three, so a newcomer reads one thing at a time.
  count = OPENING_ORDERS[state.week] ?? count;
  for (let i = 0; i < count; i++) {
    let card: OrderCard;
    [card, r] = orderCard(r, monday, number++, false, state.week < OPENING_ORDERS.length);
    orders.push(card);
  }

  let chaos: Chaos | null = null;
  let roll: number;
  [roll, r] = next(r);
  if (state.week > 0 && roll < 0.55) {
    let kind: number;
    [kind, r] = next(r);
    const openPos = state.scenario.purchaseOrders;
    if (kind < 0.25) {
      let person: (typeof CREW)[number];
      let days: number;
      [person, r] = pick(r, CREW);
      [days, r] = nextInt(r, 1, 2);
      chaos = { type: "out-sick", personId: person.id, days };
    } else if (kind < 0.5) {
      let stationId: (typeof STATIONS)[number];
      let days: number;
      [stationId, r] = pick(r, STATIONS);
      [days, r] = nextInt(r, 1, 3);
      chaos = { type: "machine-down", stationId, days };
    } else if (kind < 0.75 && openPos.length > 0) {
      let po: (typeof openPos)[number];
      [po, r] = pick(r, openPos);
      chaos = { type: "supplier-slip", poId: po.id, itemId: po.itemId, days: 7 };
    } else {
      let card: OrderCard;
      [card, r] = orderCard(r, monday, number++, true);
      orders.push(card);
      chaos = { type: "rush-order", orderId: card.id };
    }
  }
  return { rng: r, orders, chaos, nextOrderNumber: number };
}
