// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { describe, expect, it } from "vitest";
import { planScenario } from "./plan.ts";
import { releasePlannedOrder } from "./release.ts";
import { emptyScenario, scenarioItem } from "./scenario.ts";
import { scheduleScenario } from "./schedule.ts";

const bikes = () =>
  emptyScenario("2027-01-06", {
    items: [
      scenarioItem({
        id: "bike",
        replenishment: "Make",
        scrapRate: 0.5,
        policy: { reorderingPolicy: "Demand-Based Reorder" },
        bom: [{ itemId: "wheel", quantity: 2 }],
        routing: [
          {
            id: "build",
            name: "Build",
            processId: "assembly",
            order: "After Previous",
            setupTime: 0,
            setupUnit: "Total Hours",
            laborTime: 1,
            laborUnit: "Hours/Piece",
            machineTime: 0,
            machineUnit: "Total Hours"
          }
        ]
      }),
      scenarioItem({
        id: "wheel",
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    processes: [{ id: "assembly", name: "Assembly", workCenterIds: ["bench"] }],
    workCenters: [{ id: "bench", name: "Bench", alwaysOn: false, shifts: [] }],
    salesOrders: [
      { id: "so1", itemId: "bike", quantity: 4, promisedDate: "2027-02-10" }
    ]
  });

const planFor = (scenario: ReturnType<typeof bikes>, itemId: string) =>
  planScenario(scenario).items.find((item) => item.itemId === itemId)!;

describe("releasePlannedOrder", () => {
  it("turns a Make order into a job that the plan then counts as supply", () => {
    const before = bikes();
    const order = planFor(before, "bike").plannedOrders[0]!;
    const after = releasePlannedOrder(before, order);

    expect(before.jobs).toEqual([]);
    expect(after.jobs).toEqual([
      {
        id: "J-1",
        itemId: "bike",
        quantity: 4,
        scrapQuantity: 2,
        dueDate: order.dueDate,
        deadlineType: "Hard Deadline",
        priority: 1
      }
    ]);
    const bike = planFor(after, "bike");
    expect(bike.plannedOrders).toEqual([]);
    expect(bike.rows[order.week]!.openSupply).toBe(4);
  });

  it("keeps the components the planned order needed, scrap included", () => {
    const before = bikes();
    const order = planFor(before, "bike").plannedOrders[0]!;
    const total = (scenario: ReturnType<typeof bikes>) =>
      planFor(scenario, "wheel").rows.reduce(
        (sum, row) => sum + row.orderDemand + row.dependentDemand,
        0
      );
    expect(total(before)).toBe(12);
    expect(total(releasePlannedOrder(before, order))).toBe(12);
  });

  it("gives the job's operations the scrap units too", () => {
    const before = bikes();
    const after = releasePlannedOrder(
      before,
      planFor(before, "bike").plannedOrders[0]!
    );
    expect(scheduleScenario(after).operations[0]!.durationHours).toBe(6);
  });

  it("turns a Buy order into an open purchase order on its due date", () => {
    const before = bikes();
    const order = planFor(before, "wheel").plannedOrders[0]!;
    const after = releasePlannedOrder(before, order);
    expect(after.purchaseOrders).toEqual([
      { id: "PO-1", itemId: "wheel", quantity: 12, dueDate: order.dueDate }
    ]);
    const wheel = planFor(after, "wheel");
    expect(wheel.plannedOrders).toEqual([]);
    expect(wheel.messages).toEqual([]);
  });

  it("never reuses the id of an order already there", () => {
    const before = bikes();
    const order = planFor(before, "bike").plannedOrders[0]!;
    const twice = releasePlannedOrder(
      {
        ...releasePlannedOrder(before, order),
        jobs: [{ ...releasePlannedOrder(before, order).jobs[0]!, id: "J-2" }]
      },
      order
    );
    expect(twice.jobs.map((job) => job.id)).toEqual(["J-2", "J-3"]);
  });
});
