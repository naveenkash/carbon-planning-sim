// SPDX-License-Identifier: AGPL-3.0-only
// The part of the engine this game uses, written by hand. The game is compiled
// against this file, and `pnpm typecheck:engine` fails when it no longer matches
// the engine's own types, so it cannot drift without someone seeing it.

export type ReorderingPolicy =
  | "Manual Reorder"
  | "Demand-Based Reorder"
  | "Fixed Reorder Quantity"
  | "Maximum Quantity";
export type DeadlineType =
  | "No Deadline"
  | "ASAP"
  | "Soft Deadline"
  | "Hard Deadline";
export type OperationOrder = "After Previous" | "With Previous";
export type TimeUnit =
  | "Hours/Piece"
  | "Hours/100 Pieces"
  | "Hours/1000 Pieces"
  | "Minutes/Piece"
  | "Minutes/100 Pieces"
  | "Minutes/1000 Pieces"
  | "Pieces/Hour"
  | "Pieces/Minute"
  | "Seconds/Piece"
  | "Total Hours"
  | "Total Minutes";

export type ScenarioPolicy = {
  reorderingPolicy: ReorderingPolicy;
  reorderPoint: number;
  reorderQuantity: number;
  minimumOrderQuantity: number;
  maximumOrderQuantity: number;
  orderMultiple: number;
  lotSize: number;
  maximumInventoryQuantity: number;
  demandAccumulationPeriod: number;
  demandAccumulationSafetyStock: number;
};

export type ScenarioRoutingStep = {
  id: string;
  name: string;
  processId: string;
  order: OperationOrder;
  setupTime: number;
  setupUnit: TimeUnit;
  laborTime: number;
  laborUnit: TimeUnit;
  machineTime: number;
  machineUnit: TimeUnit;
};

export type ScenarioItem = {
  id: string;
  name: string;
  replenishment: "Buy" | "Make";
  leadTimeDays: number;
  onHand: number;
  scrapRate: number;
  timeFenceDays: number | null;
  policy: ScenarioPolicy;
  bom: { itemId: string; quantity: number }[];
  routing: ScenarioRoutingStep[];
};

export type ScenarioShift = {
  /** 0 is Sunday. */
  dayOfWeek: number;
  startTime: string;
  endTime: string;
};

export type ScenarioWorkCenter = {
  id: string;
  name: string;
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
  /** The person's own week. Empty means Monday to Friday, 08:00 to 16:00. */
  shifts: ScenarioShift[];
};

/** One row of the people board: a person at a work center on a day. */
export type ScenarioAssignment = {
  personId: string;
  workCenterId: string;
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
  scrapQuantity?: number;
  dueDate: string | null;
  deadlineType: DeadlineType;
  priority: number;
  /** Units already through each operation, by routing step id. */
  quantityComplete?: Record<string, number>;
};

export type Scenario = {
  today: string;
  timeZone: string;
  weeks: number;
  rescheduleToleranceDays: number;
  items: ScenarioItem[];
  processes: ScenarioProcess[];
  workCenters: ScenarioWorkCenter[];
  holidays: string[];
  salesOrders: {
    id: string;
    itemId: string;
    quantity: number;
    promisedDate: string;
  }[];
  forecasts: { itemId: string; week: number; quantity: number }[];
  purchaseOrders: {
    id: string;
    itemId: string;
    quantity: number;
    dueDate: string;
  }[];
  jobs: ScenarioJob[];
  people?: ScenarioPerson[];
  assignments?: ScenarioAssignment[];
  absences?: { personId: string; date: string }[];
  /** A work center with nobody assigned runs nothing, unless it is always on. */
  requiresStaffing?: boolean;
};

export type PlanWeek = { id: string; startDate: string; endDate: string };

export type ItemWeekRow = {
  orderDemand: number;
  forecastDemand: number;
  dependentDemand: number;
  openSupply: number;
  plannedSupply: number;
  projected: number;
};

export type PlannedOrderView = {
  id: string;
  itemId: string;
  type: "Make" | "Buy";
  quantity: number;
  scrapQuantity: number;
  releaseDate: string;
  dueDate: string;
  week: number;
  isASAP: boolean;
  policyName: string | null;
  triggerValues: Record<string, number | string | null | undefined> | null;
};

export type PlanningActionType =
  | "Order"
  | "Make"
  | "Expedite"
  | "Defer"
  | "Cancel"
  | "Increase"
  | "Decrease"
  | "Overdue"
  | "Release"
  | "Transfer"
  | "Borrow";

export type ChangeMessage = {
  itemId: string;
  type: PlanningActionType;
  orderId: string | null;
  quantity: number;
  suggestedDate: string;
  reason: string | null;
};

export type ItemPlan = {
  itemId: string;
  lowLevelCode: number;
  rows: ItemWeekRow[];
  plannedOrders: PlannedOrderView[];
  messages: ChangeMessage[];
  firstShortWeek: number | null;
};

export type PlanResult = {
  weeks: PlanWeek[];
  items: ItemPlan[];
  cycleItemIds: string[];
};

export type JobOrderRule =
  | "deadlineType"
  | "dueDate"
  | "priority"
  | "createdAt"
  | "id";

/** Epoch milliseconds. */
export type CalendarWindow = { start: number; end: number };

export type ScheduledOperationView = {
  id: string;
  jobId: string;
  name: string;
  processId: string;
  workCenterId: string | null;
  start: number | null;
  end: number | null;
  durationHours: number;
  dispatchPriority: number | null;
  needBy: string | null;
  hasConflict: boolean;
  conflictReason: string | null;
  scheduleNote: string | null;
  /** The people booked on it, by id. */
  operators: string[];
};

export type ScheduledJobView = {
  jobId: string;
  sequence: number;
  decidedBy: JobOrderRule | null;
  committedDueDate: string | null;
  projectedFinish: number | null;
  projectedFinishDay: string | null;
  late: boolean;
};

export type ScheduleResult = {
  now: number;
  jobs: ScheduledJobView[];
  operations: ScheduledOperationView[];
  openHours: Record<string, CalendarWindow[]>;
  displayEnd: number;
};

export type LocalDay = {
  dateKey: string;
  /** 0 is Sunday. */
  weekday: number;
  start: number;
  end: number;
};

export declare const MANUAL_POLICY: ScenarioPolicy;
export declare function scenarioItem(
  item: Pick<ScenarioItem, "id"> &
    Partial<Omit<ScenarioItem, "policy">> & { policy?: Partial<ScenarioPolicy> }
): ScenarioItem;
export declare function emptyScenario(
  today: string,
  scenario?: Partial<Scenario>
): Scenario;
export declare function planScenario(scenario: Scenario): PlanResult;
export declare function scheduleScenario(scenario: Scenario): ScheduleResult;
export declare function releasePlannedOrder(
  scenario: Scenario,
  order: Pick<
    PlannedOrderView,
    "itemId" | "type" | "quantity" | "scrapQuantity" | "dueDate"
  >
): Scenario;
export declare function plantTime(
  ms: number,
  timeZone: string
): { day: string; time: string };
export declare function plantDays(
  from: number,
  to: number,
  timeZone: string
): LocalDay[];
