// SPDX-License-Identifier: AGPL-3.0-only
// Which demand each ticket answers. Carbon's planner nets demand against supply
// week by week and does not say which order a planned order is for, so the game
// works it out the way a planner would by hand: first come, first served.
import type { PlanResult } from "@engine";
import type { GameState } from "./types.ts";

/** One thing a ticket is for, and how many of the ticket's units go to it. */
export type TicketFor =
  | { type: "order"; orderId: string; customer: string; quantity: number }
  /** Bikes the sales forecast expects customers to order. */
  | { type: "forecast"; quantity: number }
  /** Parts for a job already on the floor. */
  | { type: "job"; jobId: string; quantity: number }
  /** Parts for another ticket, with the customer orders that ticket is for. */
  | { type: "ticket"; ticketId: string; itemId: string; makes: number; quantity: number; orderIds: string[] }
  /** More than anything asks for: the pack size or the smallest order rounds the ticket up. */
  | { type: "extra"; quantity: number };

type Demand = { day: string; quantity: number; source: TicketFor };
type Supply = { day: string; quantity: number; ticketId: string | null };

/**
 * What every ticket in the plan is for, by ticket id.
 *
 * For each item, what is needed is lined up by day and so is what will be
 * there: the shelf first, then trucks and jobs on their day, then the tickets.
 * Each need takes from the earliest supply left, so a ticket is for the needs
 * the earlier supply could not cover.
 */
export function ticketsFor(state: GameState, plan: PlanResult): Map<string, TicketFor[]> {
  const { items, jobs, purchaseOrders } = state.scenario;
  const result = new Map<string, TicketFor[]>();
  const bomOf = (itemId: string) => items.find((item) => item.id === itemId)?.bom ?? [];
  // Parts come after what they go into, so a parent's tickets are known before its parts ask what they are for.
  const ordered = [...plan.items].sort((a, b) => a.lowLevelCode - b.lowLevelCode);
  const partNeeds = new Map<string, Demand[]>();
  const need = (itemId: string, demand: Demand) => partNeeds.set(itemId, [...(partNeeds.get(itemId) ?? []), demand]);

  // A job on the floor takes its parts when it finishes.
  for (const job of jobs) {
    for (const line of bomOf(job.itemId)) {
      need(line.itemId, {
        day: job.dueDate ?? state.scenario.today,
        quantity: line.quantity * job.quantity,
        source: { type: "job", jobId: job.id, quantity: 0 }
      });
    }
  }

  for (const planned of ordered) {
    const itemId = planned.itemId;
    const demands: Demand[] = [
      ...state.orders
        .filter((order) => order.itemId === itemId)
        .map((order) => ({
          day: order.promisedDate,
          quantity: order.quantity,
          source: { type: "order" as const, orderId: order.id, customer: order.customer, quantity: 0 }
        })),
      // Expected sales count after the real orders of their week.
      ...planned.rows.flatMap((row, week) =>
        row.forecastDemand > 0 && plan.weeks[week]
          ? [
              {
                day: `${plan.weeks[week]!.endDate}~`,
                quantity: row.forecastDemand,
                source: { type: "forecast" as const, quantity: 0 }
              }
            ]
          : []
      ),
      ...(partNeeds.get(itemId) ?? [])
    ].sort((a, b) => a.day.localeCompare(b.day));

    const onHand = items.find((item) => item.id === itemId)?.onHand ?? 0;
    const supplies: Supply[] = [
      { day: "", quantity: onHand, ticketId: null },
      ...purchaseOrders
        .filter((po) => po.itemId === itemId)
        .map((po) => ({ day: po.dueDate, quantity: po.quantity, ticketId: null })),
      ...jobs
        .filter((job) => job.itemId === itemId)
        .map((job) => ({ day: job.dueDate ?? state.scenario.today, quantity: job.quantity, ticketId: null })),
      ...planned.plannedOrders.map((order) => ({ day: order.dueDate, quantity: order.quantity, ticketId: order.id }))
    ].sort((a, b) => a.day.localeCompare(b.day) || Number(a.ticketId !== null) - Number(b.ticketId !== null));

    for (const order of planned.plannedOrders) result.set(order.id, []);
    let at = 0;
    for (const demand of demands) {
      let left = demand.quantity;
      while (left > 1e-9 && at < supplies.length) {
        const supply = supplies[at]!;
        if (supply.quantity <= 1e-9) {
          at += 1;
          continue;
        }
        const taken = Math.min(left, supply.quantity);
        supply.quantity -= taken;
        left -= taken;
        if (supply.ticketId !== null) add(result.get(supply.ticketId)!, { ...demand.source, quantity: taken });
      }
    }
    // What nothing asked for is there because of the pack size or the smallest order.
    for (const supply of supplies) {
      if (supply.ticketId !== null && supply.quantity > 1e-9)
        result.get(supply.ticketId)!.push({ type: "extra", quantity: supply.quantity });
    }

    // Each ticket for this item needs its parts on the day it starts.
    for (const order of planned.plannedOrders) {
      if (order.type !== "Make") continue;
      const orderIds = orderIdsOf(result.get(order.id) ?? []);
      for (const line of bomOf(itemId)) {
        need(line.itemId, {
          day: order.releaseDate,
          quantity: line.quantity * (order.quantity + (Number(order.scrapQuantity) || 0)),
          source: { type: "ticket", ticketId: order.id, itemId, makes: order.quantity, quantity: 0, orderIds }
        });
      }
    }
  }
  return result;
}

/** Adds a share to a ticket's list, joining it to a share for the same thing. */
function add(list: TicketFor[], share: TicketFor) {
  const same = list.find(
    (entry) =>
      entry.type === share.type &&
      (entry.type === "order" && share.type === "order"
        ? entry.orderId === share.orderId
        : entry.type === "job" && share.type === "job"
          ? entry.jobId === share.jobId
          : entry.type === "ticket" && share.type === "ticket"
            ? entry.ticketId === share.ticketId
            : true)
  );
  if (same) same.quantity += share.quantity;
  else list.push(share);
}

/** The customer orders a ticket is for, directly or through the tickets it feeds. */
/**
 * The jobs on the floor that make what an order is for: its product, or a part the shop makes for it.
 * It goes by item, not by count, so two orders for the same product point at the same jobs.
 */
export function jobIdsForItem(state: GameState, itemId: string): string[] {
  const { items, jobs } = state.scenario;
  const family = new Set<string>();
  const include = (id: string) => {
    if (family.has(id)) return;
    family.add(id);
    for (const line of items.find((item) => item.id === id)?.bom ?? []) include(line.itemId);
  };
  include(itemId);
  return jobs.filter((job) => family.has(job.itemId)).map((job) => job.id);
}

export function orderIdsOf(sources: TicketFor[]): string[] {
  return [
    ...new Set(
      sources.flatMap((source) =>
        source.type === "order" ? [source.orderId] : source.type === "ticket" ? source.orderIds : []
      )
    )
  ];
}
