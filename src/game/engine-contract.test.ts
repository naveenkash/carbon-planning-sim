// SPDX-License-Identifier: AGPL-3.0-only
// The vendored engine is Carbon's code. These stored results change only when
// a sync brings in a Carbon change that plans or schedules differently; read
// the difference, then update the snapshot on purpose.
import { describe, expect, it } from "vitest";
import {
  planScenario,
  releasePlannedOrder,
  type Scenario,
  scheduleScenario
} from "../../engine/simulator.js";
import { busyShop } from "./busy-shop.ts";

/** A shop with enough going on for the plan and the schedule to have something to say. */
const startingScenario = () => busyShop(1).scenario;

describe("the vendored Carbon engine", () => {
  it("plans a busy shop the same way", () => {
    const plan = planScenario(startingScenario());
    expect(
      plan.items.map((item) => ({
        item: item.itemId,
        orders: item.plannedOrders.map(
          (o) => `${o.type} ${o.quantity} release ${o.releaseDate} due ${o.dueDate}`
        )
      }))
    ).toMatchSnapshot();
  });

  it("schedules the first released jobs the same way", () => {
    // No people board here: this result is the engine's, with stations that run unattended.
    let scenario: Scenario = {
      ...startingScenario(),
      people: [],
      requiresStaffing: false,
      processes: startingScenario().processes.map((process) => ({ ...process, requiresAbility: false }))
    };
    const makes = planScenario(scenario)
      .items.flatMap((item) => item.plannedOrders)
      .filter((order) => order.type === "Make")
      .slice(0, 4);
    for (const order of makes) scenario = releasePlannedOrder(scenario, order);
    const schedule = scheduleScenario(scenario);
    expect({
      jobs: schedule.jobs,
      operations: schedule.operations.map((o) => ({
        id: o.id,
        workCenter: o.workCenterId,
        start: o.start === null ? null : new Date(o.start).toISOString(),
        end: o.end === null ? null : new Date(o.end).toISOString(),
        conflict: o.conflictReason
      }))
    }).toMatchSnapshot();
  });
});
