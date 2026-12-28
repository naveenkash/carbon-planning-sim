// SPDX-License-Identifier: AGPL-3.0-only
// Every number the balance bot tunes lives here.

export const STARTING_CASH = 2000;
export const STARTING_GOODWILL = 50;

/** Share of an order's payout lost for each day it ships late. */
export const LATE_FEE_RATE = 0.1;
/** An order this many days late is cancelled by the customer. */
export const CANCEL_AFTER_DAYS = 14;
/** Share of stock value paid each week to keep it on the shelf. */
export const HOLDING_RATE = 0.04;
/** A missing component is flown in at this multiple of its price. */
export const AIR_FREIGHT_MULTIPLE = 3;

export const OVERTIME_FEE = { saturday: 120, evening: 260 } as const;
export const EXPEDITE_FEE = 140;
/** A week's rent for a second machine. */
export const MACHINE_RENT = 200;
export const RUSH_FEE = 60;
/** What it costs to train one person on one more station. */
export const TRAINING_FEE = 250;

export const GOODWILL = {
  onTime: 2,
  perLateDay: -1,
  worstLate: -8,
  declined: -4,
  cancelled: -15
} as const;

/** Share of an order's payout owed to a customer whose order is lost. */
export const CANCEL_PENALTY_RATE = 0.25;

/** A call on the exact day pays this; one day off pays half. */
export const CALL_BONUS = 40;

/** What one point of goodwill is worth in the final score. */
export const GOODWILL_VALUE = 60;
/** Below this the bank closes the shop. */
export const BANKRUPT_AT = -3000;

export const clampGoodwill = (value: number) =>
  Math.max(0, Math.min(100, value));

/** The run's score: cash in hand plus what the customers' trust is worth. */
export function score(cash: number, goodwill: number): number {
  return Math.round(cash + goodwill * GOODWILL_VALUE);
}

/** Score needed for one, two and three stars. */
export const STAR_SCORES = [12000, 24000, 33000] as const;

/** Stars earned by a finished run: 0 to 3. */
export function stars(cash: number, goodwill: number): number {
  const total = score(cash, goodwill);
  return STAR_SCORES.filter((needed) => total >= needed).length;
}
