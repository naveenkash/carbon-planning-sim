// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import type { PlannedOrderView } from "./plan.ts";
import type { Scenario } from "./scenario.ts";

const nextId = (prefix: string, taken: { id: string }[]): string => {
  const ids = new Set(taken.map((row) => row.id));
  let n = taken.length + 1;
  while (ids.has(`${prefix}${n}`)) n++;
  return `${prefix}${n}`;
};

/**
 * Releases a planned order, as Make or Order does in Carbon: a Make order
 * becomes a job with a hard deadline on the order's due date, and a Buy order
 * an open purchase order line. The next plan counts it as open supply, and
 * the next schedule places the job.
 *
 * @returns a new scenario; `scenario` is not changed.
 */
export function releasePlannedOrder(
  scenario: Scenario,
  order: Pick<
    PlannedOrderView,
    "itemId" | "type" | "quantity" | "scrapQuantity" | "dueDate"
  >
): Scenario {
  if (order.type === "Buy") {
    return {
      ...scenario,
      purchaseOrders: [
        ...scenario.purchaseOrders,
        {
          id: nextId("PO-", scenario.purchaseOrders),
          itemId: order.itemId,
          quantity: order.quantity,
          dueDate: order.dueDate
        }
      ]
    };
  }
  return {
    ...scenario,
    jobs: [
      ...scenario.jobs,
      {
        id: nextId("J-", scenario.jobs),
        itemId: order.itemId,
        quantity: order.quantity,
        scrapQuantity: order.scrapQuantity,
        dueDate: order.dueDate,
        deadlineType: "Hard Deadline",
        priority: 1
      }
    ]
  };
}
