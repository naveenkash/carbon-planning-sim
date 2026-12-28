// SPDX-License-Identifier: AGPL-3.0-only
import type { DeadlineType, ReorderingPolicy, Scenario } from "@engine";
import type { Rng } from "./rng.ts";
import type { PersonId, Place, SellableId, StationId } from "./world.ts";

/** A customer order the player holds. */
export type OrderCard = {
  id: string;
  customer: string;
  itemId: SellableId;
  quantity: number;
  promisedDate: string;
  /** Cash paid when it ships on time. */
  payout: number;
  rush: boolean;
};

export type Chaos =
  | { type: "machine-down"; stationId: StationId; days: number }
  | { type: "supplier-slip"; poId: string; itemId: string; days: number }
  | { type: "rush-order"; orderId: string }
  /** A person is away for the first `days` weekdays of the week. */
  | { type: "out-sick"; personId: PersonId; days: number };

/** Where each person works on each weekday, Monday first. Null is a day off the floor. */
export type Roster = Record<PersonId, (Place | null)[]>;

export type Overtime = "saturday" | "evening";

export type Charge = {
  label: string;
  /** Positive is money in. */
  amount: number;
};

/** One operation's time on a station inside the week that ran. */
export type FloorSlot = {
  operationId: string;
  jobId: string;
  itemId: string;
  name: string;
  stationId: string;
  start: number;
  end: number;
  /** False when the week ended with the operation still running. */
  finished: boolean;
  /** Names of the people who worked it. */
  operators: string[];
};

export type WeekReport = {
  week: number;
  startDay: string;
  /** Epoch ms of the week's first and last instant. */
  start: number;
  end: number;
  slots: FloorSlot[];
  openHours: Record<string, { start: number; end: number }[]>;
  /** Who stood at each station on each day of the week, Monday first, by name. */
  crew: Record<string, string[][]>;
  /**
   * For each station with work for it as the week opened, the instant the last of that work ends.
   * That can be after the week. A station with no work for it is left out.
   */
  workUntil: Record<string, number>;
  /** A station that was broken, and the instant it came back. */
  down: { stationId: string; until: number } | null;
  received: { poId: string; itemId: string; quantity: number; day: string }[];
  completed: {
    jobId: string;
    itemId: string;
    quantity: number;
    day: string;
    at: number;
  }[];
  /** Jobs whose hours are done but that wait for a part the shop makes. */
  waiting: { jobId: string; itemId: string }[];
  shipped: {
    orderId: string;
    customer: string;
    itemId: string;
    quantity: number;
    day: string;
    lateDays: number;
    paid: number;
  }[];
  cancelled: { orderId: string; customer: string }[];
  calls: {
    jobId: string;
    called: string;
    actual: string | null;
    bonus: number;
  }[];
  charges: Charge[];
  cashBefore: number;
  cashAfter: number;
  goodwillBefore: number;
  goodwillAfter: number;
  /** The one rule that shaped the week, in the engine's own words where it has them. */
  headline: string;
};

export type GameState = {
  seed: number;
  rng: Rng;
  /** 0 is the first week; the run is over when it reaches RUN_WEEKS. */
  week: number;
  phase: "planning" | "over";
  cash: number;
  /** 0 to 100. */
  goodwill: number;
  /** The plant as Carbon's engine sees it. `today` is this week's Monday. */
  scenario: Scenario;
  orders: OrderCard[];
  /** Orders that arrived this week; only these can be declined. */
  newOrderIds: string[];
  chaos: Chaos | null;
  overtime: Partial<Record<StationId, Overtime>>;
  /** The station that has a rented second machine, if any. It stays, and costs rent, until it is sent back. */
  secondMachine?: StationId | null;
  /** Stations a person has learned in this run, on top of the ones they came with. */
  skills?: Partial<Record<PersonId, StationId[]>>;
  /** Training paid for this week. The person can work the station from next week. */
  learning?: { personId: PersonId; stationId: StationId }[];
  /** The crew plan. It stays as the player left it from week to week. */
  roster: Roster;
  /** Jobs pushed to the front this week. */
  rushedThisWeek: string[];
  /** Purchase orders pulled in this week, with the date they had before. */
  expeditedThisWeek: Record<string, string>;
  /** Purchase orders that were pulled in once; a supplier does it only once. */
  expeditedEver: string[];
  /** The player's guess of the day each job finishes. */
  calls: Record<string, string>;
  history: WeekReport[];
  nextOrderNumber: number;
  /** Numbers for the next job and purchase order; a number is never used twice in a run. */
  nextJobNumber: number;
  nextPoNumber: number;
};

/** The part of an item's reorder policy the player sets. The supplier's pack size and smallest order are not theirs to change. */
export type ReorderChange = Partial<{
  reorderingPolicy: ReorderingPolicy;
  /** Fixed Reorder Quantity and Maximum Quantity: reorder when the shelf will fall below this. */
  reorderPoint: number;
  /** Fixed Reorder Quantity: how many each order is for. */
  reorderQuantity: number;
  /** Maximum Quantity: fill the shelf back up to this. */
  maximumInventoryQuantity: number;
  /** Demand-Based Reorder: spare units to keep on the shelf. */
  demandAccumulationSafetyStock: number;
}>;

export type Move =
  | { type: "decline"; orderId: string }
  | { type: "release"; plannedOrderId: string }
  | { type: "rush"; jobId: string }
  /** How firm a job's due date is. Carbon lines jobs up by this before anything else. */
  | { type: "deadline"; jobId: string; deadlineType: DeadlineType }
  /** A job's priority number, 1 to 5. The lower number goes first between jobs that are otherwise level. */
  | { type: "priority"; jobId: string; priority: number }
  | { type: "expedite"; poId: string }
  | { type: "overtime"; stationId: StationId; shift: Overtime | null }
  /** Changes how Carbon reorders one item. Only the numbers its reorder rule uses are read. */
  | { type: "policy"; itemId: string; change: ReorderChange }
  /** Puts a person at a station for one weekday (0 is Monday) or the whole week. */
  | { type: "assign"; personId: PersonId; day: number | "week"; stationId: Place | null }
  /** Rents a second machine for a station, or sends it back with null. There is room for one. */
  | { type: "machine"; stationId: StationId | null }
  /** Pays to train a person on one more station. They can work it from next week. */
  | { type: "train"; personId: PersonId; stationId: StationId }
  | { type: "call"; jobId: string; day: string | null };

export type MoveResult = { state: GameState; refused?: string };
