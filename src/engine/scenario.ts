// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import type { Database } from "@carbon/database";

type Enums = Database["public"]["Enums"];

/** The one location and company every scenario plans. */
export const SCENARIO_LOCATION = "plant";
export const SCENARIO_COMPANY = "simulator";

/** How an item is reordered: the fields of `itemPlanning` a learner edits. */
export type ScenarioPolicy = {
  reorderingPolicy: Enums["itemReorderingPolicy"];
  reorderPoint: number;
  reorderQuantity: number;
  minimumOrderQuantity: number;
  maximumOrderQuantity: number;
  orderMultiple: number;
  lotSize: number;
  maximumInventoryQuantity: number;
  /** Weeks of demand one Demand-Based order covers. */
  demandAccumulationPeriod: number;
  demandAccumulationSafetyStock: number;
};

/** One operation of a Make item's routing. Times are per `*Unit`. */
export type ScenarioRoutingStep = {
  id: string;
  name: string;
  processId: string;
  order: Enums["methodOperationOrder"];
  setupTime: number;
  setupUnit: Enums["factor"];
  laborTime: number;
  laborUnit: Enums["factor"];
  machineTime: number;
  machineUnit: Enums["factor"];
};

export type ScenarioItem = {
  id: string;
  name: string;
  replenishment: "Buy" | "Make";
  /** Calendar days from release to receipt. */
  leadTimeDays: number;
  onHand: number;
  /** A rate: 0.1 is 10%. */
  scrapRate: number;
  /** Days from today inside which MRP places no new order; null takes none. */
  timeFenceDays: number | null;
  policy: ScenarioPolicy;
  /** A Make item's components, per one unit made. */
  bom: { itemId: string; quantity: number }[];
  /** A Make item's operations, in order. */
  routing: ScenarioRoutingStep[];
};

/** A weekday window a work center is open. `dayOfWeek`: 0 is Sunday. */
export type ScenarioShift = {
  dayOfWeek: number;
  startTime: string;
  endTime: string;
};

export type ScenarioWorkCenter = {
  id: string;
  name: string;
  /** Runs around the clock, holidays included. */
  alwaysOn: boolean;
  /** Empty means Monday to Friday, 08:00 to 16:00. */
  shifts: ScenarioShift[];
};

export type ScenarioProcess = {
  id: string;
  name: string;
  workCenterIds: string[];
  /** Its work needs a person who holds the process's ability. */
  requiresAbility?: boolean;
};

export type ScenarioPerson = {
  id: string;
  name: string;
  /** Ids of the processes whose ability this person holds. */
  abilities: string[];
  /** The person's own week. Empty means the plant's: Monday to Friday, 08:00 to 16:00. */
  shifts: ScenarioShift[];
};

/** One row of the people board: a person at a work center on a day. */
export type ScenarioAssignment = {
  personId: string;
  workCenterId: string;
  /** YYYY-MM-DD */
  date: string;
  /** Hours at this work center on a split day; absent means the whole shift. */
  hours?: number | null;
  /** Extra hours after the person's shift that day. */
  overtimeHours?: number;
};

export type ScenarioJob = {
  id: string;
  itemId: string;
  quantity: number;
  /** Extra units started to cover scrap; they need components too. */
  scrapQuantity?: number;
  dueDate: string | null;
  deadlineType: Enums["deadlineType"];
  /** Lower runs first among jobs of one deadline type and due date. */
  priority: number;
  /**
   * Units already through each operation, by routing step id. An operation
   * with every unit through is done and is not scheduled again; a started one
   * keeps only the work left and no setup.
   */
  quantityComplete?: Record<string, number>;
};

/**
 * Everything a learner can change, in the words of the product. The simulator
 * turns it into the engines' inputs; nothing here is a database row.
 */
export type Scenario = {
  /** Today in the plant, as YYYY-MM-DD. The engines never read a clock. */
  today: string;
  /** IANA time zone of the plant. */
  timeZone: string;
  /** How many weeks MRP plans. */
  weeks: number;
  /** Days an open order may sit early or late before MRP asks to move it. */
  rescheduleToleranceDays: number;
  items: ScenarioItem[];
  processes: ScenarioProcess[];
  workCenters: ScenarioWorkCenter[];
  /** Days the plant is closed, as YYYY-MM-DD. */
  holidays: string[];
  salesOrders: {
    id: string;
    itemId: string;
    quantity: number;
    promisedDate: string;
  }[];
  /** `week` counts from 0, the week that holds today. */
  forecasts: { itemId: string; week: number; quantity: number }[];
  /** Open purchase order lines; `dueDate` is the date we asked for. */
  purchaseOrders: {
    id: string;
    itemId: string;
    quantity: number;
    dueDate: string;
  }[];
  /** Released jobs, oldest first. */
  jobs: ScenarioJob[];
  people?: ScenarioPerson[];
  /** The people board. Empty means work centers run with nobody named. */
  assignments?: ScenarioAssignment[];
  /** Days a person is away, whatever the board says. */
  absences?: { personId: string; date: string }[];
  /** A work center with nobody assigned runs nothing, unless it is always on. */
  requiresStaffing?: boolean;
};

/** A policy that orders nothing; spread it and set the fields a policy reads. */
export const MANUAL_POLICY: ScenarioPolicy = {
  reorderingPolicy: "Manual Reorder",
  reorderPoint: 0,
  reorderQuantity: 0,
  minimumOrderQuantity: 0,
  maximumOrderQuantity: 0,
  orderMultiple: 0,
  lotSize: 0,
  maximumInventoryQuantity: 0,
  demandAccumulationPeriod: 1,
  demandAccumulationSafetyStock: 0
};

/** An item with no stock, no policy and no method; pass what the case needs. */
export function scenarioItem(
  item: Pick<ScenarioItem, "id"> &
    Partial<Omit<ScenarioItem, "policy">> & { policy?: Partial<ScenarioPolicy> }
): ScenarioItem {
  return {
    name: item.id,
    replenishment: "Buy",
    leadTimeDays: 7,
    onHand: 0,
    scrapRate: 0,
    timeFenceDays: null,
    bom: [],
    routing: [],
    ...item,
    policy: { ...MANUAL_POLICY, ...item.policy }
  };
}

/** A plant with nothing in it, eight planning weeks from `today`. */
export function emptyScenario(
  today: string,
  scenario: Partial<Scenario> = {}
): Scenario {
  return {
    today,
    timeZone: "UTC",
    weeks: 8,
    rescheduleToleranceDays: 7,
    items: [],
    processes: [],
    workCenters: [],
    holidays: [],
    salesOrders: [],
    forecasts: [],
    purchaseOrders: [],
    jobs: [],
    people: [],
    assignments: [],
    absences: [],
    requiresStaffing: false,
    ...scenario
  };
}
