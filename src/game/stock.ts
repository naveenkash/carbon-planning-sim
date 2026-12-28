// SPDX-License-Identifier: AGPL-3.0-only
// What the shop has, what it is waiting for and what each thing is made of,
// read from the same scenario Carbon's planner reads. Nothing here plans: the
// "suggested" numbers are MRP's own tickets, only added up.
import type { PlanResult, PlannedOrderView, ScenarioItem, ScenarioPolicy } from "@engine";
import { addDays } from "./dates.ts";
import type { GameState } from "./types.ts";
import { SELLABLE, STATION_NAME, type StationId, UNIT_VALUE } from "./world.ts";

/** How an item gets onto the shelf, and who takes it off. */
export type StockGroup = "sell" | "make" | "buy";

export type StockLine = {
  itemId: string;
  name: string;
  group: StockGroup;
  /** Units on the shelf today. */
  onHand: number;
  /** Units already ordered and not yet in: trucks for a bought item, open jobs for a made one. */
  coming: number;
  /** The day the next truck lands; null for a made item or when no truck is out. */
  nextArrival: string | null;
  /** Units already promised: to customers for a bike, to started jobs for a part. */
  needed: number;
  /** What the promises exceed the shelf and the open orders by. */
  short: number;
  /** Units on MRP tickets to release this week. */
  suggested: number;
  /** Days from ordering to arrival, or from starting to finishing. */
  leadTimeDays: number;
  /** A supplier's pack size and smallest order; 0 when there is none. */
  orderMultiple: number;
  minimumOrder: number;
  /** How Carbon reorders it. */
  policy: ScenarioPolicy;
};

export type RecipeStep = {
  name: string;
  station: string;
  /** Hours of work for each unit. */
  hoursEach: number;
  /** Hours to set the station up, once for the job. */
  setupHours: number;
};

/** One line of a product's tree: an item, and how many go into one finished unit. */
export type ProductNode = {
  itemId: string;
  name: string;
  source: "Make" | "Buy";
  /** Units in one finished product. */
  quantity: number;
  onHand: number;
  leadTimeDays: number;
  /** Its own steps; empty for a bought item. */
  steps: RecipeStep[];
  children: ProductNode[];
};

/** Everything about one thing the shop sells: what it is built from and how long that takes. */
export type Product = {
  itemId: string;
  name: string;
  /** What one sells for. */
  price: number;
  tree: ProductNode;
  /** Hours of work in one unit, its made parts included. */
  workHours: number;
  /** Setup hours when each made item in it runs as one job. */
  setupHours: number;
  /** Those work hours by station, in the order of the workshop. */
  byStation: { station: string; hours: number }[];
  /** What the bought parts of one unit cost. */
  boughtCost: number;
  /** The longest chain of lead times, bought part first: the wait from an empty shelf. */
  chain: { name: string; days: number; source: "Make" | "Buy" }[];
  /** Every item of the bill of material with the time it takes, the finished product first. */
  times: ItemTime[];
  /** The delivery days of the bought parts, added up. */
  boughtDays: number;
};

/** The time one item of a product takes: delivery days for a bought part, hours of work for a made one. */
export type ItemTime = {
  itemId: string;
  name: string;
  source: "Make" | "Buy";
  /** Units in one finished product. */
  quantity: number;
  /** Days from ordering to arrival; 0 for a made item. */
  days: number;
  /** Hours of work for the units one product needs, setup not included; 0 for a bought part. */
  hours: number;
};

/**
 * Days between an order being ready and its leaving. The game has no carrier:
 * an order leaves on its due day, or on the day its bikes are finished if that is later.
 */
export const SHIPPING_DAYS = 0;

/** A part a ticket's job would use, against what is on the shelf now. */
export type TicketPart = { itemId: string; name: string; needed: number; onHand: number };

const groupOf = (item: ScenarioItem): StockGroup =>
  (SELLABLE as readonly string[]).includes(item.id) ? "sell" : item.replenishment === "Make" ? "make" : "buy";

const GROUP_ORDER: Record<StockGroup, number> = { sell: 0, make: 1, buy: 2 };

/** Units a job takes off the shelf: scrap is made from parts too. */
const startedUnits = (job: { quantity: number; scrapQuantity?: number }) =>
  job.quantity + (Number(job.scrapQuantity) || 0);

/**
 * One line for each item: on the shelf, on the way, already promised, and what
 * MRP asks for this week. A job takes its parts when it finishes, so every open
 * job still counts as needing all of them.
 */
export function stockLines(state: GameState, plan: PlanResult): StockLine[] {
  const { items, jobs, purchaseOrders, today } = state.scenario;
  const lastDay = addDays(today, 6);
  const byId = new Map(items.map((item) => [item.id, item]));

  const needed = new Map<string, number>();
  const add = (itemId: string, quantity: number) => needed.set(itemId, (needed.get(itemId) ?? 0) + quantity);
  for (const order of state.orders) add(order.itemId, order.quantity);
  for (const job of jobs)
    for (const line of byId.get(job.itemId)?.bom ?? []) add(line.itemId, line.quantity * startedUnits(job));

  return items
    .map((item): StockLine => {
      const group = groupOf(item);
      const trucks = purchaseOrders.filter((po) => po.itemId === item.id);
      const coming =
        item.replenishment === "Make"
          ? jobs.filter((job) => job.itemId === item.id).reduce((sum, job) => sum + job.quantity, 0)
          : trucks.reduce((sum, po) => sum + po.quantity, 0);
      const want = needed.get(item.id) ?? 0;
      const suggested = (plan.items.find((planned) => planned.itemId === item.id)?.plannedOrders ?? [])
        .filter((order) => order.releaseDate <= lastDay)
        .reduce((sum, order) => sum + order.quantity, 0);
      return {
        itemId: item.id,
        name: item.name,
        group,
        onHand: item.onHand,
        coming,
        nextArrival: item.replenishment === "Make" ? null : (trucks.map((po) => po.dueDate).sort()[0] ?? null),
        needed: want,
        short: Math.max(0, want - item.onHand - coming),
        suggested,
        leadTimeDays: item.leadTimeDays,
        orderMultiple: item.policy.orderMultiple,
        minimumOrder: item.policy.minimumOrderQuantity,
        policy: item.policy
      };
    })
    .sort((a, b) => GROUP_ORDER[a.group] - GROUP_ORDER[b.group]);
}

/** Hours for one unit; the workshop's routings are all written per piece. */
const hoursEach = (time: number, unit: string) =>
  unit === "Hours/Piece" ? time : unit === "Minutes/Piece" ? time / 60 : 0;
const hoursOnce = (time: number, unit: string) =>
  unit === "Total Hours" ? time : unit === "Total Minutes" ? time / 60 : 0;

const stepsOf = (item: ScenarioItem): RecipeStep[] =>
  item.routing.map((step) => ({
    name: step.name,
    station: STATION_NAME[step.processId as StationId] ?? step.processId,
    // Carbon takes the longer of the hands-on time and the machine's own time; they run together.
    hoursEach: Math.max(hoursEach(step.laborTime, step.laborUnit), hoursEach(step.machineTime, step.machineUnit)),
    setupHours: hoursOnce(step.setupTime, step.setupUnit)
  }));

/**
 * One sellable item opened up: its parts down to what is bought, the hours of
 * work in one unit, and how long it takes when nothing is on the shelf.
 */
export function product(state: GameState, itemId: string): Product | null {
  const { items } = state.scenario;
  const byId = new Map(items.map((item) => [item.id, item]));
  const top = byId.get(itemId);
  if (!top) return null;

  // A bill of material that names itself would never end; a part already on the path stops there.
  const build = (item: ScenarioItem, quantity: number, path: string[]): ProductNode => ({
    itemId: item.id,
    name: item.name,
    source: item.replenishment,
    quantity,
    onHand: item.onHand,
    leadTimeDays: item.leadTimeDays,
    steps: item.replenishment === "Make" ? stepsOf(item) : [],
    children:
      item.replenishment === "Make"
        ? item.bom.flatMap((line) => {
            const part = byId.get(line.itemId);
            return part && !path.includes(part.id) ? [build(part, quantity * line.quantity, [...path, item.id])] : [];
          })
        : []
  });
  const tree = build(top, 1, []);

  const stationHours = new Map<string, number>();
  let setupHours = 0;
  let boughtCost = 0;
  const walk = (node: ProductNode) => {
    if (node.source === "Buy") boughtCost += node.quantity * (UNIT_VALUE[node.itemId] ?? 0);
    for (const step of node.steps) {
      stationHours.set(step.station, (stationHours.get(step.station) ?? 0) + step.hoursEach * node.quantity);
      setupHours += step.setupHours;
    }
    node.children.forEach(walk);
  };
  walk(tree);

  const longest = (node: ProductNode): ProductNode[] => {
    const below = node.children.map(longest).sort((a, b) => days(b) - days(a))[0] ?? [];
    return [...below, node];
  };
  const days = (nodes: ProductNode[]) => nodes.reduce((sum, node) => sum + node.leadTimeDays, 0);

  const times: ItemTime[] = [];
  const list = (node: ProductNode) => {
    times.push({
      itemId: node.itemId,
      name: node.name,
      source: node.source,
      quantity: node.quantity,
      days: node.source === "Buy" ? node.leadTimeDays : 0,
      hours: node.steps.reduce((sum, step) => sum + step.hoursEach * node.quantity, 0)
    });
    node.children.forEach(list);
  };
  list(tree);

  const order = Object.values(STATION_NAME) as string[];
  const byStation = [...stationHours]
    .map(([station, hours]) => ({ station, hours }))
    .sort((a, b) => order.indexOf(a.station) - order.indexOf(b.station));
  return {
    itemId: top.id,
    name: top.name,
    price: UNIT_VALUE[top.id] ?? 0,
    tree,
    workHours: byStation.reduce((sum, entry) => sum + entry.hours, 0),
    setupHours,
    byStation,
    boughtCost,
    chain: longest(tree).map((node) => ({ name: node.name, days: node.leadTimeDays, source: node.source })),
    times,
    boughtDays: times.reduce((sum, entry) => sum + entry.days, 0)
  };
}

/** The parts the job on a MAKE ticket would use, with what the shelf holds today. */
export function ticketParts(
  state: GameState,
  order: Pick<PlannedOrderView, "itemId" | "quantity" | "scrapQuantity">
): TicketPart[] {
  const { items } = state.scenario;
  const made = items.find((item) => item.id === order.itemId);
  const units = order.quantity + (Number(order.scrapQuantity) || 0);
  return (made?.bom ?? []).map((line) => {
    const part = items.find((item) => item.id === line.itemId);
    return {
      itemId: line.itemId,
      name: part?.name ?? line.itemId,
      needed: line.quantity * units,
      onHand: part?.onHand ?? 0
    };
  });
}
