// SPDX-License-Identifier: AGPL-3.0-only
import {
  type PlanResult,
  planScenario,
  releasePlannedOrder,
  type Scenario,
  type ScenarioAssignment,
  type ScenarioShift,
  type ScheduleResult,
  scheduleScenario,
  type DeadlineType,
  type ReorderingPolicy
} from "@engine";
import { addDays, DAY_MS, daysBetween, HOUR_MS, msToDay } from "./dates.ts";
import { draw } from "./deck.ts";
import {
  AIR_FREIGHT_MULTIPLE,
  BANKRUPT_AT,
  CALL_BONUS,
  CANCEL_AFTER_DAYS,
  CANCEL_PENALTY_RATE,
  clampGoodwill,
  EXPEDITE_FEE,
  GOODWILL,
  HOLDING_RATE,
  LATE_FEE_RATE,
  MACHINE_RENT,
  OVERTIME_FEE,
  RUSH_FEE,
  STARTING_CASH,
  STARTING_GOODWILL,
  TRAINING_FEE
} from "./economy.ts";
import { rng } from "./rng.ts";
import type { Charge, FloorSlot, GameState, Move, MoveResult, OrderCard, Roster, WeekReport } from "./types.ts";
import {
  baseOf,
  CREW,
  isSecond,
  PERSON_NAME,
  type PersonId,
  type Place,
  type StationId,
  placeName,
  secondOf,
  RUN_WEEKS,
  STATION_NAME,
  STATIONS,
  FORECAST_FROM_WEEK,
  salesForecast,
  startingScenario,
  UNIT_VALUE
} from "./world.ts";

const WEEKDAYS = [1, 2, 3, 4, 5];
/** Weeks after this one that the crew is taken to be at their home stations. */
const ROSTER_WEEKS_AHEAD = 12;
const EVENING_HOURS = 6;

/** Carbon's reorder policies, the simplest to read first. */
export const REORDER_POLICIES = [
  "Demand-Based Reorder",
  "Fixed Reorder Quantity",
  "Maximum Quantity",
  "Manual Reorder"
] as const satisfies readonly ReorderingPolicy[];
export const MAX_REORDER_NUMBER = 500;
/** The level and the order size a reorder rule starts from, before the pack size rounds it up. */
const REORDER_START = 12;

/** Carbon's deadline types, in the order its scheduler takes jobs. */
export const DEADLINE_TYPES = [
  "ASAP",
  "Hard Deadline",
  "Soft Deadline",
  "No Deadline"
] as const satisfies readonly DeadlineType[];
/** A job starts in the middle, so it can be moved ahead of others as well as behind them. */
const DEFAULT_PRIORITY = 3;
export const MAX_PRIORITY = 5;

/** Every place somebody can work this week: the four stations, and the second machine if one is rented. */
export function places(state: GameState): Place[] {
  return state.secondMachine ? [...STATIONS, secondOf(state.secondMachine)] : [...STATIONS];
}

/** The stations a person can work: the ones they came with, and the ones they have learned in this run. */
export function abilitiesOf(state: GameState, personId: PersonId): StationId[] {
  const own: readonly StationId[] = CREW.find((person) => person.id === personId)?.abilities ?? [];
  const learned = state.skills?.[personId] ?? [];
  return [...own, ...learned.filter((id) => !own.includes(id))];
}

/** Everyone at their home station, Monday to Friday. */
function homeRoster(): Roster {
  return Object.fromEntries(CREW.map((person) => [person.id, WEEKDAYS.map(() => person.home)])) as Roster;
}

/** True when the person is away on that day of this week (0 is Monday). */
export function isAway(state: GameState, personId: PersonId, day: number): boolean {
  return state.chaos?.type === "out-sick" && state.chaos.personId === personId && day < state.chaos.days;
}

/**
 * The people at a station on a day of this week (0 is Monday, 5 is Saturday).
 * A paid Saturday shift is worked by the station's Friday crew.
 */
export function crewAt(state: GameState, stationId: Place, day: number): PersonId[] {
  // A second machine keeps its station's hours, so a Saturday shift covers both.
  if (day === 5 && state.overtime[baseOf(stationId)] !== "saturday") return [];
  if (day > 5) return [];
  const from = Math.min(day, 4);
  return CREW.filter((person) => state.roster[person.id]?.[from] === stationId && !isAway(state, person.id, day)).map(
    (person) => person.id
  );
}

/** Adds the cards of a Monday's deal to the state and to the engine's sales orders. */
function deal(state: GameState): GameState {
  const dealt = draw(state);
  let scenario: Scenario = {
    ...state.scenario,
    salesOrders: [
      ...state.scenario.salesOrders,
      ...dealt.orders.map((card) => ({
        id: card.id,
        itemId: card.itemId,
        quantity: card.quantity,
        promisedDate: card.promisedDate
      }))
    ]
  };
  if (dealt.chaos?.type === "supplier-slip") {
    const slip = dealt.chaos;
    scenario = {
      ...scenario,
      purchaseOrders: scenario.purchaseOrders.map((po) =>
        po.id === slip.poId ? { ...po, dueDate: addDays(po.dueDate, slip.days) } : po
      )
    };
  }
  return {
    ...state,
    rng: dealt.rng,
    scenario,
    orders: [...state.orders, ...dealt.orders],
    newOrderIds: dealt.orders.map((card) => card.id),
    chaos: dealt.chaos,
    nextOrderNumber: dealt.nextOrderNumber
  };
}

/** Releases every suggestion MRP wants released by the end of this week. */
export function releaseAllDue(state: GameState): GameState {
  const lastDay = addDays(state.scenario.today, 6);
  for (let guard = 0; guard < 80; guard++) {
    const order = currentPlan(state)
      .items.flatMap((item) => item.plannedOrders)
      .find((planned) => planned.releaseDate <= lastDay);
    if (!order) break;
    const next = applyMove(state, { type: "release", plannedOrderId: order.id });
    if (next.refused) break;
    state = next.state;
  }
  return state;
}

const blank = (seed: number, scenario: Scenario): GameState => ({
  seed,
  rng: rng(seed),
  week: 0,
  phase: "planning",
  cash: STARTING_CASH,
  goodwill: STARTING_GOODWILL,
  scenario,
  orders: [],
  newOrderIds: [],
  chaos: null,
  overtime: {},
  roster: homeRoster(),
  rushedThisWeek: [],
  expeditedThisWeek: {},
  expeditedEver: [],
  calls: {},
  history: [],
  nextOrderNumber: 1,
  nextJobNumber: 1,
  nextPoNumber: 1
});

/** A new run. The same seed always deals the same orders and the same luck. */
export function newGame(seed: number): GameState {
  return newGameIn(seed, startingScenario());
}

/** A new run in a workshop other than the usual one: same deck and luck, other bills, routings and shelves. */
export function newGameIn(seed: number, scenario: Scenario): GameState {
  return deal(blank(seed, scenario));
}

/**
 * What MRP suggests for the plant as it stands.
 *
 * MRP keeps asking for a part it needed before any new order could land, even
 * with a truck for it already on the road. Ordering again cannot land sooner
 * than that truck, so a suggestion a truck already answers as early as any new
 * order could is left out: the move that helps is to expedite the truck.
 */
export function currentPlan(state: GameState): PlanResult {
  const plan = planScenario(state.scenario);
  const { today, items, purchaseOrders } = state.scenario;
  return {
    ...plan,
    items: plan.items.map((planned) => {
      const lead = items.find((item) => item.id === planned.itemId)?.leadTimeDays ?? 0;
      const soonest = addDays(today, lead);
      let spoken = 0;
      const plannedOrders = planned.plannedOrders.filter((order) => {
        if (order.type !== "Buy" || order.dueDate >= soonest) return true;
        const onTheRoad = purchaseOrders
          .filter((po) => po.itemId === planned.itemId && po.dueDate > order.dueDate && po.dueDate <= soonest)
          .reduce((sum, po) => sum + po.quantity, 0);
        if (onTheRoad - spoken < order.quantity) return true;
        spoken += order.quantity;
        return false;
      });
      return plannedOrders.length === planned.plannedOrders.length ? planned : { ...planned, plannedOrders };
    })
  };
}

/**
 * The plant as it runs this week: overtime and a broken machine change one
 * station's hours. Only this week is ever played out, so a weekly pattern is
 * enough to carry them.
 */
export function weekScenario(state: GameState): Scenario {
  const down = state.chaos?.type === "machine-down" ? state.chaos : null;
  const second = state.secondMachine ?? null;
  // Carbon's way to add a machine: a second work center on the same process. Work goes to whichever finishes it first.
  const workCenters = second
    ? [
        ...state.scenario.workCenters,
        { id: secondOf(second), name: placeName(secondOf(second)), alwaysOn: false, shifts: [] }
      ]
    : state.scenario.workCenters;
  return {
    ...state.scenario,
    processes: second
      ? state.scenario.processes.map((process) =>
          process.id === second ? { ...process, workCenterIds: [second, secondOf(second)] } : process
        )
      : state.scenario.processes,
    workCenters: workCenters.map((workCenter) => {
      const overtime = state.overtime[baseOf(workCenter.id)];
      // A breakdown stops the machine that broke, not the one beside it.
      const closed = down?.stationId === workCenter.id ? down.days : 0;
      if (!overtime && closed === 0) return workCenter;
      const days = WEEKDAYS.slice(closed);
      const shifts: ScenarioShift[] = days.map((dayOfWeek) => ({
        dayOfWeek,
        startTime: "08:00",
        endTime: overtime === "evening" ? "22:00" : "16:00"
      }));
      if (overtime === "saturday") {
        shifts.push({ dayOfWeek: 6, startTime: "08:00", endTime: "16:00" });
      }
      return { ...workCenter, shifts };
    }),
    // Carbon gives work only to a person who has the ability for the process, so a learned station goes on the person.
    people: state.skills
      ? (state.scenario.people ?? []).map((person) => ({
          ...person,
          abilities: abilitiesOf(state, person.id as PersonId)
        }))
      : state.scenario.people,
    assignments: boardRows(state),
    absences:
      state.chaos?.type === "out-sick"
        ? Array.from({ length: state.chaos.days }, (_, day) => ({
            personId: (state.chaos as { personId: PersonId }).personId,
            date: addDays(state.scenario.today, day)
          }))
        : []
  };
}

/**
 * Carbon's people board for the run: this week as the player set it, and the
 * weeks after it with everyone at home, so that work past Friday still has
 * hands. Evening overtime is extra hours for whoever is at the station.
 */
function boardRows(state: GameState): ScenarioAssignment[] {
  const monday = state.scenario.today;
  const rows: ScenarioAssignment[] = [];
  for (const stationId of places(state)) {
    for (let day = 0; day <= 5; day++) {
      for (const personId of crewAt(state, stationId, day)) {
        rows.push({
          personId,
          workCenterId: stationId,
          date: addDays(monday, day),
          overtimeHours: day < 5 && state.overtime[baseOf(stationId)] === "evening" ? EVENING_HOURS : 0
        });
      }
    }
  }
  for (let week = 1; week <= ROSTER_WEEKS_AHEAD; week++) {
    for (const person of CREW) {
      for (let day = 0; day < 5; day++) {
        rows.push({
          personId: person.id,
          workCenterId: person.home,
          date: addDays(monday, week * 7 + day)
        });
      }
    }
  }
  return rows;
}

/**
 * The hours each station can work: the hours it is open on days somebody is
 * at it. A station is one machine, so more people do not add hours; they
 * share the labor and finish sooner.
 */
export function staffedHours(
  state: GameState,
  schedule: ScheduleResult
): Record<string, { start: number; end: number }[]> {
  const staffed = new Set(
    boardRows(state)
      .filter(
        (row) =>
          !(
            state.chaos?.type === "out-sick" &&
            state.chaos.personId === row.personId &&
            daysBetween(state.scenario.today, row.date) < state.chaos.days
          )
      )
      .map((row) => `${row.workCenterId}|${row.date}`)
  );
  return Object.fromEntries(
    Object.entries(schedule.openHours).map(([stationId, windows]) => [
      stationId,
      windows.filter((open) => staffed.has(`${stationId}|${msToDay(open.start)}`))
    ])
  );
}

/** The schedule Carbon's engine gives the week as the player has set it up. */
export function weekSchedule(state: GameState): ScheduleResult {
  return scheduleScenario(weekScenario(state));
}

/**
 * The priority moves that put one job just before another, or just after it when it is ahead of it now.
 * Carbon looks at priority only between jobs with the same deadline type and due date, and breaks a tie
 * by which job was released first. So one number on the moved job is not always enough: it would also pass
 * every other job that shares the target's priority. Then the fewest numbers that give the order asked for
 * are changed, and the moved job's own is the one changed whenever that alone does it.
 */
export function placeJob(
  state: GameState,
  movingId: string,
  targetId: string
): { moves: Extract<Move, { type: "priority" }>[] } | { refused: string } | null {
  const jobs = state.scenario.jobs;
  const moving = jobs.find((job) => job.id === movingId);
  const target = jobs.find((job) => job.id === targetId);
  if (!moving || !target || moving.id === target.id) return null;
  if (moving.deadlineType !== target.deadlineType) {
    return {
      refused: `${moving.id} stays where it is: its deadline type is not the same as that of ${target.id}, and the type decides first. Press Change to set it.`
    };
  }
  if (moving.dueDate !== target.dueDate) {
    return {
      refused: `${moving.id} stays where it is: it is not due the same day as ${target.id}, and the due date decides before priority does.`
    };
  }
  const level = new Set(
    jobs
      .filter((job) => job.deadlineType === target.deadlineType && job.dueDate === target.dueDate)
      .map((job) => job.id)
  );
  const orderOf = (at: GameState) =>
    weekSchedule(at)
      .jobs.map((job) => job.jobId)
      .filter((id) => level.has(id));
  const now = orderOf(state);
  const up = now.indexOf(movingId) > now.indexOf(targetId);
  const wanted = now.filter((id) => id !== movingId);
  wanted.splice(wanted.indexOf(targetId) + (up ? 0 : 1), 0, movingId);
  if (wanted.join() === now.join()) return { moves: [] };

  const priorityOf = (id: string) => jobs.find((job) => job.id === id)!.priority;
  /** True when Carbon already puts `first` before `second` at the same priority. */
  const tied = (first: string, second: string) =>
    priorityOf(first) === priorityOf(second) && now.indexOf(first) < now.indexOf(second);
  const single = new Map([[movingId, up ? target.priority - 1 : target.priority + 1]]);
  const later = new Map<string, number>();
  wanted.forEach((id, i) =>
    later.set(
      id,
      i === 0
        ? priorityOf(id)
        : Math.max(priorityOf(id), later.get(wanted[i - 1]!)! + (tied(wanted[i - 1]!, id) ? 0 : 1))
    )
  );
  const sooner = new Map<string, number>();
  for (let i = wanted.length - 1; i >= 0; i--) {
    const id = wanted[i]!;
    sooner.set(
      id,
      i === wanted.length - 1
        ? priorityOf(id)
        : Math.min(priorityOf(id), sooner.get(wanted[i + 1]!)! - (tied(id, wanted[i + 1]!) ? 0 : 1))
    );
  }
  const tries = [single, later, sooner]
    .map((numbers) =>
      [...numbers]
        .filter(([id, priority]) => priority !== priorityOf(id))
        .map(([jobId, priority]) => ({ type: "priority" as const, jobId, priority }))
    )
    .filter((moves) => moves.length > 0 && moves.every((move) => move.priority >= 1 && move.priority <= MAX_PRIORITY))
    .sort((a, b) => a.length - b.length);
  for (const moves of tries) {
    const after = {
      ...state,
      scenario: {
        ...state.scenario,
        jobs: jobs.map((job) => ({
          ...job,
          priority: moves.find((move) => move.jobId === job.id)?.priority ?? job.priority
        }))
      }
    };
    if (orderOf(after).join() === wanted.join()) return { moves };
  }
  return {
    refused: `There is no priority from 1 to ${MAX_PRIORITY} that puts ${moving.id} ${up ? "just before" : "just after"} ${target.id}. Change the priority of one of the jobs between them, then try again.`
  };
}

/** Fees the player has committed to this week; charged when the week runs. */
export function plannedCharges(state: GameState): Charge[] {
  const charges: Charge[] = [];
  for (const stationId of STATIONS) {
    const shift = state.overtime[stationId];
    if (shift) {
      charges.push({
        label: `${shift === "saturday" ? "Saturday" : "Evening"} shift, ${STATION_NAME[stationId]}`,
        amount: -OVERTIME_FEE[shift]
      });
    }
  }
  if (state.secondMachine) {
    charges.push({ label: `Rent, second ${STATION_NAME[state.secondMachine]}`, amount: -MACHINE_RENT });
  }
  for (const lesson of state.learning ?? []) {
    charges.push({
      label: `Training, ${PERSON_NAME[lesson.personId]} on the ${STATION_NAME[lesson.stationId]}`,
      amount: -TRAINING_FEE
    });
  }
  for (const jobId of state.rushedThisWeek) {
    charges.push({ label: `${jobId} made ASAP`, amount: -RUSH_FEE });
  }
  for (const poId of Object.keys(state.expeditedThisWeek)) {
    charges.push({ label: `Sooner delivery of ${poId}`, amount: -EXPEDITE_FEE });
  }
  return charges;
}

const refuse = (state: GameState, refused: string): MoveResult => ({
  state,
  refused
});

/**
 * Plays one move in the planning phase. A move that cannot be played returns
 * the state unchanged and says why.
 */
export function applyMove(state: GameState, move: Move): MoveResult {
  if (state.phase !== "planning") return refuse(state, "The run is over.");
  const { scenario } = state;

  switch (move.type) {
    case "decline": {
      if (!state.newOrderIds.includes(move.orderId)) {
        return refuse(state, "Only an order that arrived this week can be declined.");
      }
      return {
        state: {
          ...state,
          goodwill: clampGoodwill(state.goodwill + GOODWILL.declined),
          orders: state.orders.filter((card) => card.id !== move.orderId),
          newOrderIds: state.newOrderIds.filter((id) => id !== move.orderId),
          scenario: {
            ...scenario,
            salesOrders: scenario.salesOrders.filter((order) => order.id !== move.orderId)
          }
        }
      };
    }

    case "release": {
      const order = currentPlan(state)
        .items.flatMap((item) => item.plannedOrders)
        .find((planned) => planned.id === move.plannedOrderId);
      if (!order) return refuse(state, "That ticket is no longer there.");
      const released = releasePlannedOrder(scenario, order);
      if (order.type === "Make") {
        // The id is what the player reads everywhere, so it says what the job makes.
        const made = scenario.items.find((item) => item.id === order.itemId)?.name ?? order.itemId;
        const id = `${made} job ${state.nextJobNumber}`;
        return {
          state: {
            ...state,
            nextJobNumber: state.nextJobNumber + 1,
            scenario: {
              ...released,
              jobs: released.jobs.map((job, index) =>
                index === released.jobs.length - 1 ? { ...job, id, priority: DEFAULT_PRIORITY } : job
              )
            }
          }
        };
      }
      const poId = `PO-${state.nextPoNumber}`;
      // A supplier needs its lead time: an order cannot arrive sooner than that.
      const item = scenario.items.find((i) => i.id === order.itemId);
      const earliest = addDays(scenario.today, item?.leadTimeDays ?? 0);
      const purchaseOrders = released.purchaseOrders.map((po, index) =>
        index === released.purchaseOrders.length - 1
          ? { ...po, id: poId, dueDate: po.dueDate < earliest ? earliest : po.dueDate }
          : po
      );
      return {
        state: {
          ...state,
          nextPoNumber: state.nextPoNumber + 1,
          scenario: { ...released, purchaseOrders }
        }
      };
    }

    case "rush": {
      const job = scenario.jobs.find((j) => j.id === move.jobId);
      if (!job) return refuse(state, "That job is not on the floor.");
      const rushed = state.rushedThisWeek.includes(job.id);
      if (!rushed && job.deadlineType === "ASAP") {
        return refuse(state, "That job is already ASAP.");
      }
      return {
        state: {
          ...state,
          rushedThisWeek: rushed
            ? state.rushedThisWeek.filter((id) => id !== job.id)
            : [...state.rushedThisWeek, job.id],
          scenario: {
            ...scenario,
            jobs: scenario.jobs.map((j) =>
              j.id === job.id ? { ...j, deadlineType: rushed ? "Hard Deadline" : "ASAP" } : j
            )
          }
        }
      };
    }

    case "expedite": {
      const po = scenario.purchaseOrders.find((p) => p.id === move.poId);
      if (!po) return refuse(state, "That purchase order is not open.");
      const before = state.expeditedThisWeek[po.id];
      if (before !== undefined) {
        const { [po.id]: _undone, ...rest } = state.expeditedThisWeek;
        return {
          state: {
            ...state,
            expeditedThisWeek: rest,
            expeditedEver: state.expeditedEver.filter((id) => id !== po.id),
            scenario: {
              ...scenario,
              purchaseOrders: scenario.purchaseOrders.map((p) => (p.id === po.id ? { ...p, dueDate: before } : p))
            }
          }
        };
      }
      if (state.expeditedEver.includes(po.id)) {
        return refuse(state, "The supplier has already brought that truck in sooner once.");
      }
      const tomorrow = addDays(scenario.today, 1);
      const sooner = addDays(po.dueDate, -7);
      const dueDate = sooner < tomorrow ? tomorrow : sooner;
      if (dueDate >= po.dueDate) {
        return refuse(state, "That order already arrives as soon as it can.");
      }
      return {
        state: {
          ...state,
          expeditedThisWeek: { ...state.expeditedThisWeek, [po.id]: po.dueDate },
          expeditedEver: [...state.expeditedEver, po.id],
          scenario: {
            ...scenario,
            purchaseOrders: scenario.purchaseOrders.map((p) => (p.id === po.id ? { ...p, dueDate } : p))
          }
        }
      };
    }

    case "overtime": {
      if (!STATIONS.includes(move.stationId)) {
        return refuse(state, "There is no such station.");
      }
      const { [move.stationId]: _old, ...rest } = state.overtime;
      return {
        state: {
          ...state,
          overtime: move.shift ? { ...rest, [move.stationId]: move.shift } : rest
        }
      };
    }

    case "machine": {
      const current = state.secondMachine ?? null;
      if (move.stationId !== null && !STATIONS.includes(move.stationId))
        return refuse(state, "There is no such station.");
      if (move.stationId === current) {
        return refuse(
          state,
          current
            ? `The ${STATION_NAME[current]} already has a second machine.`
            : "There is no second machine to send back."
        );
      }
      // Anyone at the machine that leaves goes back to the first one.
      const roster = Object.fromEntries(
        Object.entries(state.roster).map(([personId, week]) => [
          personId,
          week.map((place) => (place !== null && isSecond(place) ? baseOf(place) : place))
        ])
      ) as Roster;
      return { state: { ...state, secondMachine: move.stationId, roster } };
    }

    case "policy": {
      const item = scenario.items.find((entry) => entry.id === move.itemId);
      if (!item) return refuse(state, "There is no such item.");
      const policy = { ...item.policy, ...move.change };
      if (!REORDER_POLICIES.includes(policy.reorderingPolicy)) return refuse(state, "There is no such reorder rule.");
      const numbers = [
        policy.reorderPoint,
        policy.reorderQuantity,
        policy.maximumInventoryQuantity,
        policy.demandAccumulationSafetyStock
      ];
      if (numbers.some((n) => !Number.isInteger(n) || n < 0 || n > MAX_REORDER_NUMBER)) {
        return refuse(state, `A reorder number is a whole number from 0 to ${MAX_REORDER_NUMBER}.`);
      }
      // A rule picked for the first time starts from numbers that work, sized to the supplier's pack.
      if (move.change.reorderingPolicy && move.change.reorderingPolicy !== item.policy.reorderingPolicy) {
        const pack = Math.max(1, item.policy.orderMultiple, item.policy.minimumOrderQuantity);
        const lot = Math.ceil(REORDER_START / pack) * pack;
        if (
          policy.reorderingPolicy !== "Demand-Based Reorder" &&
          policy.reorderingPolicy !== "Manual Reorder" &&
          policy.reorderPoint === 0
        )
          policy.reorderPoint = lot;
        if (policy.reorderingPolicy === "Fixed Reorder Quantity" && policy.reorderQuantity === 0)
          policy.reorderQuantity = lot;
        if (policy.reorderingPolicy === "Maximum Quantity" && policy.maximumInventoryQuantity <= policy.reorderPoint)
          policy.maximumInventoryQuantity = policy.reorderPoint + lot;
      }
      if (policy.reorderingPolicy === "Fixed Reorder Quantity" && policy.reorderQuantity < 1) {
        return refuse(state, "Each order must be for at least 1.");
      }
      if (policy.reorderingPolicy === "Maximum Quantity" && policy.maximumInventoryQuantity <= policy.reorderPoint) {
        return refuse(state, "The maximum must be more than the level that starts an order.");
      }
      if ((Object.keys(policy) as (keyof typeof policy)[]).every((key) => policy[key] === item.policy[key])) {
        return refuse(state, "That is the rule it already has.");
      }
      return {
        state: {
          ...state,
          scenario: {
            ...scenario,
            items: scenario.items.map((entry) => (entry.id === item.id ? { ...entry, policy } : entry))
          }
        }
      };
    }

    case "deadline": {
      const job = scenario.jobs.find((j) => j.id === move.jobId);
      if (!job) return refuse(state, "That job is not on the floor.");
      if (!DEADLINE_TYPES.includes(move.deadlineType)) return refuse(state, "There is no such deadline type.");
      if (job.deadlineType === move.deadlineType) return refuse(state, "That job already has that deadline type.");
      if (move.deadlineType !== "ASAP" && move.deadlineType !== "No Deadline" && !job.dueDate) {
        return refuse(state, "That job has no due date to keep.");
      }
      // Only making a job ASAP costs money, and the fee comes back if it is undone in the same week.
      const paid = state.rushedThisWeek.includes(job.id);
      const rushedThisWeek =
        move.deadlineType === "ASAP"
          ? [...state.rushedThisWeek, job.id]
          : paid
            ? state.rushedThisWeek.filter((id) => id !== job.id)
            : state.rushedThisWeek;
      return {
        state: {
          ...state,
          rushedThisWeek,
          scenario: {
            ...scenario,
            jobs: scenario.jobs.map((j) => (j.id === job.id ? { ...j, deadlineType: move.deadlineType } : j))
          }
        }
      };
    }

    case "priority": {
      const job = scenario.jobs.find((j) => j.id === move.jobId);
      if (!job) return refuse(state, "That job is not on the floor.");
      if (!Number.isInteger(move.priority) || move.priority < 1 || move.priority > MAX_PRIORITY) {
        return refuse(state, `A priority is a number from 1 to ${MAX_PRIORITY}.`);
      }
      if (job.priority === move.priority) return refuse(state, "That job already has that priority.");
      return {
        state: {
          ...state,
          scenario: {
            ...scenario,
            jobs: scenario.jobs.map((j) => (j.id === job.id ? { ...j, priority: move.priority } : j))
          }
        }
      };
    }

    case "assign": {
      const person = CREW.find((member) => member.id === move.personId);
      if (!person) return refuse(state, "There is no such person.");
      const station = move.stationId;
      if (station !== null && !places(state).includes(station)) return refuse(state, "There is no such station.");
      // A second machine needs the same training as the first.
      if (station !== null && !abilitiesOf(state, person.id).includes(baseOf(station))) {
        return refuse(state, `${person.name} is not trained on the ${STATION_NAME[baseOf(station)]}.`);
      }
      const days = move.day === "week" ? [0, 1, 2, 3, 4] : [move.day];
      if (days.some((day) => !Number.isInteger(day) || day < 0 || day > 4)) {
        return refuse(state, "The crew plan covers Monday to Friday.");
      }
      if (move.day !== "week" && isAway(state, person.id, move.day)) {
        return refuse(state, `${person.name} is away that day.`);
      }
      const week = [...(state.roster[person.id] ?? WEEKDAYS.map(() => person.home))];
      for (const day of days) week[day] = station;
      return { state: { ...state, roster: { ...state.roster, [person.id]: week } } };
    }

    case "train": {
      const person = CREW.find((member) => member.id === move.personId);
      if (!person) return refuse(state, "There is no such person.");
      if (!STATIONS.includes(move.stationId)) return refuse(state, "There is no such station.");
      if (abilitiesOf(state, person.id).includes(move.stationId)) {
        return refuse(state, `${person.name} is already trained on the ${STATION_NAME[move.stationId]}.`);
      }
      const learning = state.learning ?? [];
      if (learning.some((lesson) => lesson.personId === person.id && lesson.stationId === move.stationId)) {
        return refuse(state, `${person.name} is already learning the ${STATION_NAME[move.stationId]}.`);
      }
      return { state: { ...state, learning: [...learning, { personId: person.id, stationId: move.stationId }] } };
    }

    case "call": {
      if (!scenario.jobs.some((j) => j.id === move.jobId)) {
        return refuse(state, "That job is not on the floor.");
      }
      const { [move.jobId]: _old, ...rest } = state.calls;
      return {
        state: {
          ...state,
          calls: move.day ? { ...rest, [move.jobId]: move.day } : rest
        }
      };
    }
  }
}

/** Hours a station could work between two instants. */
function openHoursBetween(
  hours: Record<string, { start: number; end: number }[]>,
  stationId: string,
  from: number,
  to: number
): number {
  let ms = 0;
  for (const open of hours[stationId] ?? []) {
    ms += Math.max(0, Math.min(open.end, to) - Math.max(open.start, from));
  }
  return ms / HOUR_MS;
}

const money = (value: number) => Math.round(value * 100) / 100;

/**
 * Runs the week. Carbon's scheduler places every operation; the game then
 * books what the week really did: trucks received, units made, jobs finished,
 * orders shipped, money moved. Returns the state on the next Monday, with the
 * week's report added to its history.
 */
export function advanceWeek(state: GameState): GameState {
  if (state.phase !== "planning") return state;
  const advanced = runWeek(state);
  if (advanced.phase === "over") return advanced;
  // From this Monday the planner also plans for the bikes sales expects to sell.
  const next =
    advanced.week === FORECAST_FROM_WEEK
      ? { ...advanced, scenario: { ...advanced.scenario, forecasts: salesForecast() } }
      : advanced;
  return deal(next);
}

/** One week of the shop, without dealing the next Monday's cards. */
function runWeek(state: GameState): GameState {
  const today = state.scenario.today;
  const schedule = weekSchedule(state);
  const start = schedule.now;
  const end = start + 7 * DAY_MS;
  const nextMonday = addDays(today, 7);

  const charges: Charge[] = [...plannedCharges(state)];
  const onHand = new Map(state.scenario.items.map((item) => [item.id, item.onHand]));
  const itemName = (id: string) => state.scenario.items.find((item) => item.id === id)?.name ?? id;
  let goodwill = state.goodwill;

  const staffed = staffedHours(state, schedule);
  // How long each station has work for it. A step the scheduler could place nowhere still needs its station.
  const workUntil: Record<string, number> = {};
  for (const operation of schedule.operations) {
    if (!operation.workCenterId) continue;
    if (operation.start !== null && operation.end !== null && operation.end <= operation.start) continue;
    const until = operation.end ?? Number.MAX_SAFE_INTEGER;
    workUntil[operation.workCenterId] = Math.max(workUntil[operation.workCenterId] ?? 0, until);
  }
  // What each job got done, and which jobs finished.
  const slots: FloorSlot[] = [];
  const completedJobs: WeekReport["completed"] = [];
  const jobs = state.scenario.jobs.map((job) => {
    const item = state.scenario.items.find((i) => i.id === job.itemId);
    const total = job.quantity + (Number(job.scrapQuantity) || 0);
    const done = { ...job.quantityComplete };
    let lastEnd = start;
    for (const operation of schedule.operations) {
      if (operation.jobId !== job.id) continue;
      if (operation.start === null || operation.end === null) continue;
      if (operation.start >= end || !operation.workCenterId) continue;
      const stepId = operation.id.slice(job.id.length + 1);
      const finished = operation.end <= end;
      const before = Math.max(0, Number(done[stepId]) || 0);
      const worked = openHoursBetween(staffed, operation.workCenterId, operation.start, Math.min(operation.end, end));
      // A team finishes sooner than the hours on the routing, so the share done
      // is the part of the step's own working time that fell in this week.
      const whole = openHoursBetween(staffed, operation.workCenterId, operation.start, operation.end);
      // Setup comes first and makes no pieces: the pieces done are the share of the hours after it.
      // Carbon counts setup as done once a step has pieces done, so the hours left next week come out
      // as the hours of this step that did not fit in this one. A step stopped during its setup has
      // made nothing, and sets up again.
      const step = item?.routing.find((entry) => entry.id === stepId);
      const setup = before > 0 || step?.setupUnit !== "Total Hours" ? 0 : Number(step.setupTime) || 0;
      const share =
        finished || whole <= 0 ? 1 : whole <= setup ? 0 : Math.min(1, Math.max(0, (worked - setup) / (whole - setup)));
      done[stepId] = finished ? total : before + (total - before) * share;
      lastEnd = Math.max(lastEnd, Math.min(operation.end, end));
      if (operation.end > operation.start) {
        slots.push({
          operationId: operation.id,
          jobId: job.id,
          itemId: job.itemId,
          name: operation.name,
          stationId: operation.workCenterId,
          start: operation.start,
          end: Math.min(operation.end, end),
          finished,
          operators: operation.operators.map((id) => PERSON_NAME[id as PersonId] ?? id)
        });
      }
    }
    const complete = (item?.routing ?? []).every((step) => (Number(done[step.id]) || 0) >= total);
    if (complete) {
      completedJobs.push({
        jobId: job.id,
        itemId: job.itemId,
        quantity: job.quantity,
        day: msToDay(Math.min(lastEnd, end - 1)),
        at: lastEnd
      });
    }
    return { job: { ...job, quantityComplete: done }, complete };
  });

  // Day by day: trucks in, finished jobs to stock, then ship what is due.
  const received: WeekReport["received"] = [];
  const shipped: WeekReport["shipped"] = [];
  let purchaseOrders = state.scenario.purchaseOrders;
  let openOrders = [...state.orders].sort(
    (a, b) => a.promisedDate.localeCompare(b.promisedDate) || a.id.localeCompare(b.id)
  );
  const lastDay = addDays(today, 6);
  const makes = new Set(state.scenario.items.filter((item) => item.replenishment === "Make").map((item) => item.id));
  const booked = new Set<string>();
  /** Jobs with their work done, and the made part each still waits for. */
  const waiting = new Map<string, string>();
  completedJobs.sort((a, b) => a.at - b.at || a.jobId.localeCompare(b.jobId));
  for (let offset = 0; offset < 7; offset++) {
    const day = addDays(today, offset);

    for (const po of purchaseOrders.filter((p) => p.dueDate <= day)) {
      onHand.set(po.itemId, (onHand.get(po.itemId) ?? 0) + po.quantity);
      received.push({ poId: po.id, itemId: po.itemId, quantity: po.quantity, day });
      charges.push({
        label: `Paid for ${po.quantity} ${itemName(po.itemId)} (${po.id})`,
        amount: -money(po.quantity * (UNIT_VALUE[po.itemId] ?? 0))
      });
    }
    purchaseOrders = purchaseOrders.filter((p) => p.dueDate > day);

    // A job whose work is done goes to stock once its parts are there. The
    // scheduler plans hours, not materials: a part the shop makes itself has
    // to come off its own job first, so the assembly waits for it. A bought
    // part that is missing is flown in at a price.
    for (const finished of completedJobs) {
      if (finished.day > day || booked.has(finished.jobId)) continue;
      const made = jobs.find((j) => j.job.id === finished.jobId)?.job;
      const item = state.scenario.items.find((i) => i.id === finished.itemId);
      const started = finished.quantity + (Number(made?.scrapQuantity) || 0);
      const short = (item?.bom ?? []).find(
        (line) => makes.has(line.itemId) && (onHand.get(line.itemId) ?? 0) < line.quantity * started
      );
      if (short) {
        waiting.set(finished.jobId, short.itemId);
        continue;
      }
      waiting.delete(finished.jobId);
      booked.add(finished.jobId);
      finished.day = day;
      for (const line of item?.bom ?? []) {
        const needed = line.quantity * started;
        const have = onHand.get(line.itemId) ?? 0;
        const missing = Math.max(0, needed - have);
        onHand.set(line.itemId, Math.max(0, have - needed));
        if (missing > 0) {
          charges.push({
            label: `Flown in: ${money(missing)} ${itemName(line.itemId)} missing for ${finished.jobId}`,
            amount: -money(missing * (UNIT_VALUE[line.itemId] ?? 0) * AIR_FREIGHT_MULTIPLE)
          });
        }
      }
      onHand.set(finished.itemId, (onHand.get(finished.itemId) ?? 0) + finished.quantity);
    }

    // An order ships in the week it is due, or later; the oldest promise first.
    const stillOpen: OrderCard[] = [];
    for (const card of openOrders) {
      const have = onHand.get(card.itemId) ?? 0;
      if (card.promisedDate > lastDay || have < card.quantity) {
        stillOpen.push(card);
        continue;
      }
      const lateDays = Math.max(0, daysBetween(card.promisedDate, day));
      const paid = money(card.payout * Math.max(0, 1 - LATE_FEE_RATE * lateDays));
      onHand.set(card.itemId, have - card.quantity);
      shipped.push({
        orderId: card.id,
        customer: card.customer,
        itemId: card.itemId,
        quantity: card.quantity,
        day,
        lateDays,
        paid
      });
      charges.push({
        label:
          lateDays === 0
            ? `${card.customer} paid for ${card.id}`
            : `${card.customer} paid for ${card.id}, ${lateDays} ${lateDays === 1 ? "day" : "days"} late`,
        amount: paid
      });
      goodwill += lateDays === 0 ? GOODWILL.onTime : Math.max(GOODWILL.worstLate, GOODWILL.perLateDay * lateDays);
    }
    openOrders = stillOpen;
  }

  const lastWeek = state.week + 1 >= RUN_WEEKS;
  // A customer who has waited too long walks away.
  const cancelled: WeekReport["cancelled"] = [];
  openOrders = openOrders.filter((card) => {
    const overdue = daysBetween(card.promisedDate, nextMonday);
    // When the run closes, every broken promise counts: no week is left to mend it.
    if (overdue <= (lastWeek ? 0 : CANCEL_AFTER_DAYS)) return true;
    cancelled.push({ orderId: card.id, customer: card.customer });
    // At the close an unkept promise is a very late order, not a lost customer.
    goodwill += overdue > CANCEL_AFTER_DAYS ? GOODWILL.cancelled : GOODWILL.worstLate;
    charges.push({
      label:
        overdue > CANCEL_AFTER_DAYS
          ? `Penalty: ${card.customer} cancelled ${card.id}`
          : `Penalty: ${card.id} for ${card.customer} was still not shipped at the close`,
      amount: -money(card.payout * CANCEL_PENALTY_RATE)
    });
    return false;
  });

  let stockValue = 0;
  for (const [itemId, quantity] of onHand) {
    stockValue += quantity * (UNIT_VALUE[itemId] ?? 0);
  }
  if (stockValue > 0) {
    charges.push({
      label: "Cost of keeping stock",
      amount: -money(stockValue * HOLDING_RATE)
    });
  }

  const calls: WeekReport["calls"] = Object.entries(state.calls).map(([jobId, called]) => {
    const actual = schedule.jobs.find((j) => j.jobId === jobId)?.projectedFinishDay ?? null;
    const off = actual === null ? null : Math.abs(daysBetween(called, actual));
    const bonus = off === 0 ? CALL_BONUS : off === 1 ? CALL_BONUS / 2 : 0;
    if (bonus > 0) {
      charges.push({
        label: `Guessed ${jobId} ${off === 0 ? "to the day" : "one day off"}`,
        amount: bonus
      });
    }
    return { jobId, called, actual, bonus };
  });

  const cashAfter = money(state.cash + charges.reduce((sum, charge) => sum + charge.amount, 0));
  goodwill = clampGoodwill(goodwill);

  const report: WeekReport = {
    week: state.week,
    startDay: today,
    start,
    end,
    slots: slots.sort((a, b) => a.start - b.start),
    openHours: Object.fromEntries(
      places(state).map((id) => [
        id,
        (staffed[id] ?? [])
          .filter((open) => open.end > start && open.start < end)
          .map((open) => ({
            start: Math.max(open.start, start),
            end: Math.min(open.end, end)
          }))
      ])
    ),
    workUntil,
    crew: Object.fromEntries(
      places(state).map((id) => [
        id,
        [0, 1, 2, 3, 4, 5, 6].map((day) => crewAt(state, id, day).map((personId) => PERSON_NAME[personId]))
      ])
    ),
    down:
      state.chaos?.type === "machine-down"
        ? {
            stationId: state.chaos.stationId,
            until: start + state.chaos.days * DAY_MS
          }
        : null,
    received,
    completed: completedJobs.filter((c) => booked.has(c.jobId)),
    waiting: [...waiting].map(([jobId, itemId]) => ({ jobId, itemId })),
    shipped,
    cancelled,
    calls,
    charges,
    cashBefore: state.cash,
    cashAfter,
    goodwillBefore: state.goodwill,
    goodwillAfter: goodwill,
    headline: headline(state, schedule, shipped, cancelled, [...waiting], itemName)
  };

  const cancelledIds = new Set(cancelled.map((c) => c.orderId));
  const shippedIds = new Set(shipped.map((s) => s.orderId));
  const week = state.week + 1;
  // Training paid for this week is done: from next Monday the person can work the station.
  const learned = state.learning ?? [];
  const skills = learned.reduce<NonNullable<GameState["skills"]>>(
    (all, lesson) => ({ ...all, [lesson.personId]: [...(all[lesson.personId] ?? []), lesson.stationId] }),
    state.skills ?? {}
  );
  const over = week >= RUN_WEEKS || cashAfter < BANKRUPT_AT;
  const advanced: GameState = {
    ...state,
    week,
    phase: over ? "over" : "planning",
    cash: cashAfter,
    goodwill,
    scenario: {
      ...state.scenario,
      today: nextMonday,
      items: state.scenario.items.map((item) => ({
        ...item,
        onHand: money(onHand.get(item.id) ?? 0)
      })),
      purchaseOrders,
      jobs: jobs.filter((j) => !booked.has(j.job.id)).map((j) => j.job),
      salesOrders: state.scenario.salesOrders.filter(
        (order) => !shippedIds.has(order.id) && !cancelledIds.has(order.id)
      ),
      // Week 0 of the forecast is always the week that holds today.
      forecasts: state.scenario.forecasts.map((row) => ({ ...row, week: row.week - 1 })).filter((row) => row.week >= 0)
    },
    orders: openOrders,
    newOrderIds: [],
    chaos: null,
    overtime: {},
    ...(learned.length > 0 ? { skills, learning: [] } : {}),
    rushedThisWeek: [],
    expeditedThisWeek: {},
    calls: {},
    history: [...state.history, report]
  };
  return advanced;
}

const RULE: Record<string, string> = {
  deadlineType: "the deadline type decides first: ASAP, then hard, then soft, then no deadline",
  dueDate: "the job with the earlier due date claims the machines first",
  priority: "with the same due date, the lower priority number goes first",
  createdAt: "with everything else equal, the job released first goes first",
  id: "with everything else equal, the job released first goes first"
};

/** The one thing worth telling the player about the week. */
function headline(
  state: GameState,
  schedule: ScheduleResult,
  shipped: WeekReport["shipped"],
  cancelled: WeekReport["cancelled"],
  waiting: [string, string][],
  itemName: (id: string) => string
): string {
  if (cancelled.length > 0 && state.week + 1 >= RUN_WEEKS) {
    return `The run closed with ${cancelled.length} ${cancelled.length === 1 ? "promise" : "promises"} unkept. A backlog that builds quietly is paid for at the end.`;
  }
  if (cancelled.length > 0) {
    return `${cancelled[0]?.customer} gave up waiting and cancelled. An order more than two weeks late is lost.`;
  }
  const held = waiting[0];
  if (held) {
    return `${held[0]} had its hours done but no ${itemName(held[1])} to finish with. Start the job that makes that part a week ahead, when its ticket says to.`;
  }
  const sick = state.chaos?.type === "out-sick" ? state.chaos : null;
  if (sick) {
    const empty = STATIONS.filter((id) =>
      [0, 1, 2, 3, 4].some((day) => day < sick.days && crewAt(state, id, day).length === 0)
    );
    if (empty.length > 0) {
      return `${PERSON_NAME[sick.personId]} was away and nobody covered the ${STATION_NAME[empty[0]!]}. A station with nobody at it makes nothing.`;
    }
  }
  const down = state.chaos?.type === "machine-down" ? state.chaos : null;
  if (down) {
    return `The ${STATION_NAME[down.stationId]} was down for ${down.days} ${down.days === 1 ? "day" : "days"}; every job that needed it waited.`;
  }
  const worst = [...shipped].sort((a, b) => b.lateDays - a.lateDays)[0];
  if (worst && worst.lateDays > 0) {
    return `${worst.customer} got ${worst.orderId} ${worst.lateDays} ${worst.lateDays === 1 ? "day" : "days"} late, and paid less for it. The bikes were not on the shelf when the promise came due.`;
  }
  // A job a day past the start of its demand week is normal; three is a queue.
  const lateJob = schedule.jobs.find(
    (job) =>
      job.late &&
      job.committedDueDate !== null &&
      job.projectedFinishDay !== null &&
      daysBetween(job.committedDueDate, job.projectedFinishDay) >= 3
  );
  if (lateJob) {
    const reason = schedule.operations.find(
      (operation) => operation.jobId === lateJob.jobId && operation.conflictReason
    )?.conflictReason;
    if (reason) return `${lateJob.jobId} is waiting its turn. ${reason}.`;
  }
  const decided = schedule.jobs.find((job) => job.decidedBy);
  if (decided?.decidedBy) {
    return `${decided.jobId} waited its turn: ${RULE[decided.decidedBy]}.`;
  }
  if (shipped.length > 0) return "Everything that was due shipped on time.";
  if (schedule.jobs.length === 0) {
    return "Nothing was made: no job was started. A ticket does nothing until you press its button.";
  }
  return "A quiet week on the floor.";
}
