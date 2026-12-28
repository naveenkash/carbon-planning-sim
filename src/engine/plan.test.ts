// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

// 2027-01-06 is a Wednesday. Weeks start on Sunday, so week 0 is 3–9 January
// and week N starts on 3 January + 7N days.

import { describe, expect, it } from "vitest";
import { type ItemPlan, planScenario } from "./plan.ts";
import {
  emptyScenario,
  type Scenario,
  type ScenarioItem,
  scenarioItem
} from "./scenario.ts";

const TODAY = "2027-01-06";

const plant = (scenario: Partial<Scenario>) => emptyScenario(TODAY, scenario);

function planOf(scenario: Scenario, itemId: string): ItemPlan {
  const plan = planScenario(scenario).items.find((i) => i.itemId === itemId);
  if (!plan) throw new Error(`No plan for ${itemId}`);
  return plan;
}

const orders = (plan: ItemPlan) =>
  plan.plannedOrders.map((o) => [o.week, o.quantity]);

const demandBased = (item: Partial<ScenarioItem> = {}) =>
  scenarioItem({
    id: "part",
    ...item,
    policy: { reorderingPolicy: "Demand-Based Reorder", ...item.policy }
  });

const sale = (quantity: number, promisedDate: string, itemId = "part") => ({
  id: `sale:${itemId}:${promisedDate}`,
  itemId,
  quantity,
  promisedDate
});

describe("planScenario", () => {
  it("releases a planned order its lead time before the day it is due", () => {
    const plan = planOf(
      plant({
        items: [demandBased({ leadTimeDays: 10 })],
        salesOrders: [sale(5, "2027-02-10")]
      }),
      "part"
    );
    expect(plan.plannedOrders).toHaveLength(1);
    const [order] = plan.plannedOrders;
    expect(order).toMatchObject({ type: "Buy", quantity: 5, week: 5 });
    // due on the first day of the week the demand falls in
    expect(order!.dueDate).toBe("2027-02-07");
    expect(order!.releaseDate).toBe("2027-01-28");
    expect(order!.isASAP).toBe(false);
  });

  it("orders nothing for a Manual Reorder item and shows the week it runs short", () => {
    const plan = planOf(
      plant({
        items: [scenarioItem({ id: "part", onHand: 3 })],
        salesOrders: [sale(5, "2027-01-20")]
      }),
      "part"
    );
    expect(plan.plannedOrders).toEqual([]);
    expect(plan.firstShortWeek).toBe(2);
    expect(plan.rows[2]!.projected).toBe(-2);
  });

  it("raises a Demand-Based order to the minimum, then up to the multiple", () => {
    const item = (policy: ScenarioItem["policy"] | object) =>
      plant({
        items: [demandBased({ policy: policy as ScenarioItem["policy"] })],
        salesOrders: [sale(7, "2027-02-10")]
      });
    expect(orders(planOf(item({}), "part"))).toEqual([[5, 7]]);
    expect(orders(planOf(item({ minimumOrderQuantity: 20 }), "part"))).toEqual([
      [5, 20]
    ]);
    expect(orders(planOf(item({ orderMultiple: 5 }), "part"))).toEqual([
      [5, 10]
    ]);
    expect(
      orders(
        planOf(item({ minimumOrderQuantity: 12, orderMultiple: 5 }), "part")
      )
    ).toEqual([[5, 15]]);
  });

  it("splits a Demand-Based order into lots", () => {
    const plan = planOf(
      plant({
        items: [demandBased({ policy: { lotSize: 4 } as never })],
        salesOrders: [sale(10, "2027-02-10")]
      }),
      "part"
    );
    // full lots first, the remainder last
    expect(orders(plan)).toEqual([
      [5, 4],
      [5, 4],
      [5, 2]
    ]);
  });

  it("covers the demand of one accumulation window with one order", () => {
    const scenario = (demandAccumulationPeriod: number) =>
      plant({
        items: [demandBased({ policy: { demandAccumulationPeriod } as never })],
        salesOrders: [
          sale(2, "2027-01-20"),
          sale(3, "2027-01-27"),
          sale(4, "2027-02-03")
        ]
      });
    expect(orders(planOf(scenario(1), "part"))).toEqual([
      [2, 2],
      [3, 3],
      [4, 4]
    ]);
    expect(planOf(scenario(4), "part").plannedOrders).toHaveLength(2);
  });

  it("keeps the safety stock of a Demand-Based item", () => {
    const plan = planOf(
      plant({
        items: [
          demandBased({
            onHand: 10,
            policy: { demandAccumulationSafetyStock: 6 } as never
          })
        ],
        salesOrders: [sale(8, "2027-02-10")]
      }),
      "part"
    );
    expect(orders(plan)).toEqual([[5, 4]]);
    expect(plan.rows[5]!.projected).toBe(6);
  });

  it("repeats the fixed quantity until stock is back at the reorder point", () => {
    const plan = planOf(
      plant({
        items: [
          scenarioItem({
            id: "part",
            onHand: 10,
            policy: {
              reorderingPolicy: "Fixed Reorder Quantity",
              reorderPoint: 10,
              reorderQuantity: 6
            }
          })
        ],
        salesOrders: [sale(15, "2027-02-10")]
      }),
      "part"
    );
    // 10 − 15 = −5: three orders of 6 bring it to 13, at or above 10
    expect(orders(plan)).toEqual([
      [5, 6],
      [5, 6],
      [5, 6]
    ]);
    expect(plan.rows[5]!.projected).toBe(13);
  });

  it("fills a Maximum Quantity item to its maximum once it is below the reorder point", () => {
    const item = (onHand: number) =>
      plant({
        items: [
          scenarioItem({
            id: "part",
            onHand,
            policy: {
              reorderingPolicy: "Maximum Quantity",
              reorderPoint: 10,
              maximumInventoryQuantity: 40
            }
          })
        ],
        salesOrders: [sale(5, "2027-02-10")]
      });
    const short = planOf(item(12), "part");
    expect(orders(short)).toEqual([[5, 33]]);
    expect(short.rows[5]!.projected).toBe(40);
    // 15 − 5 = 10 is not below the reorder point
    expect(planOf(item(15), "part").plannedOrders).toEqual([]);
  });

  it("does not plan the forecast of a Fixed Reorder Quantity item", () => {
    const scenario = (
      reorderingPolicy: ScenarioItem["policy"]["reorderingPolicy"]
    ) =>
      plant({
        items: [
          scenarioItem({
            id: "part",
            policy: { reorderingPolicy, reorderQuantity: 5 }
          })
        ],
        forecasts: [{ itemId: "part", week: 4, quantity: 9 }]
      });
    expect(
      planOf(scenario("Demand-Based Reorder"), "part").rows[4]!.forecastDemand
    ).toBe(9);
    const fixed = planOf(scenario("Fixed Reorder Quantity"), "part");
    expect(fixed.rows[4]!.forecastDemand).toBe(0);
    expect(fixed.plannedOrders).toEqual([]);
  });

  it("lets a sales order consume the forecast of its own week and the week after", () => {
    const scenario = (week: number) =>
      plant({
        items: [demandBased()],
        salesOrders: [sale(6, "2027-02-10")],
        forecasts: [{ itemId: "part", week, quantity: 4 }]
      });
    const demand = (week: number) => {
      const plan = planOf(scenario(week), "part");
      return plan.rows.reduce(
        (sum, row) =>
          sum + row.orderDemand + row.forecastDemand + row.dependentDemand,
        0
      );
    };
    expect(demand(5)).toBe(6); // its own week
    expect(demand(6)).toBe(6); // one week forward
    expect(demand(7)).toBe(10); // two weeks forward is out of reach
    expect(demand(1)).toBe(6); // four weeks back
    expect(demand(0)).toBe(10); // five weeks back is out of reach
  });

  it("needs a planned Make order's components in its release week, scrap included", () => {
    const scenario = plant({
      items: [
        demandBased({
          id: "bike",
          replenishment: "Make",
          leadTimeDays: 7,
          scrapRate: 0.1,
          bom: [{ itemId: "wheel", quantity: 2 }]
        }),
        demandBased({ id: "wheel", leadTimeDays: 14 })
      ],
      salesOrders: [sale(10, "2027-02-10", "bike")]
    });
    const bike = planOf(scenario, "bike");
    expect(bike.plannedOrders).toHaveLength(1);
    expect(bike.plannedOrders[0]).toMatchObject({
      type: "Make",
      quantity: 10,
      scrapQuantity: 1,
      week: 5,
      releaseDate: "2027-01-31"
    });
    const wheel = planOf(scenario, "wheel");
    expect(wheel.lowLevelCode).toBe(1);
    // (10 + 1 scrap) × 2, in week 4: the week the bike order is released
    expect(wheel.rows[4]!.dependentDemand).toBe(22);
    expect(orders(wheel)).toEqual([[4, 22]]);
    expect(wheel.plannedOrders[0]!.releaseDate).toBe("2027-01-17");
  });

  it("counts an open job as supply and its components as demand", () => {
    const scenario = plant({
      items: [
        demandBased({
          id: "bike",
          replenishment: "Make",
          bom: [{ itemId: "wheel", quantity: 2 }]
        }),
        demandBased({ id: "wheel" })
      ],
      salesOrders: [sale(4, "2027-02-10", "bike")],
      jobs: [
        {
          id: "job1",
          itemId: "bike",
          quantity: 4,
          dueDate: "2027-02-08",
          deadlineType: "Hard Deadline",
          priority: 1
        }
      ]
    });
    const bike = planOf(scenario, "bike");
    expect(bike.rows[5]!.openSupply).toBe(4);
    expect(bike.plannedOrders).toEqual([]);
    // the job's wheels are needed its lead time (7 days) before it is due
    expect(planOf(scenario, "wheel").rows[4]!.orderDemand).toBe(8);
  });

  it("asks to expedite an open purchase order that lands after it is needed", () => {
    const plan = planOf(
      plant({
        items: [demandBased()],
        salesOrders: [sale(4, "2027-01-27")],
        purchaseOrders: [
          { id: "po1", itemId: "part", quantity: 4, dueDate: "2027-02-24" }
        ]
      }),
      "part"
    );
    expect(plan.plannedOrders).toEqual([]);
    expect(plan.messages).toHaveLength(1);
    expect(plan.messages[0]).toMatchObject({
      type: "Expedite",
      orderId: "po1",
      quantity: 4
    });
    // until the planner acts, the order is where it is and stock runs short
    expect(plan.firstShortWeek).toBe(3);
  });

  it("leaves an open order alone inside the reschedule tolerance", () => {
    const messages = (rescheduleToleranceDays: number) =>
      planOf(
        plant({
          rescheduleToleranceDays,
          items: [demandBased()],
          salesOrders: [sale(4, "2027-02-10")],
          purchaseOrders: [
            { id: "po1", itemId: "part", quantity: 4, dueDate: "2027-01-25" }
          ]
        }),
        "part"
      ).messages.map((m) => m.type);
    expect(messages(7)).toEqual(["Defer"]);
    expect(messages(30)).toEqual([]);
  });

  it("starts a new order at the end of the time fence", () => {
    const order = (timeFenceDays: number | null) =>
      planOf(
        plant({
          items: [demandBased({ leadTimeDays: 0, timeFenceDays })],
          salesOrders: [sale(5, "2027-01-13")]
        }),
        "part"
      ).plannedOrders[0]!;
    expect(order(null).releaseDate).toBe("2027-01-10");
    expect(order(21).releaseDate).toBe("2027-01-27");
  });

  it("marks an order ASAP when its release day is already past", () => {
    const order = (leadTimeDays: number) =>
      planOf(
        plant({
          items: [demandBased({ leadTimeDays })],
          salesOrders: [sale(5, "2027-01-20")]
        }),
        "part"
      ).plannedOrders[0]!;
    expect(order(7).isASAP).toBe(false);
    expect(order(30).isASAP).toBe(true);
  });

  it("puts demand that is past due in the first week and drops demand past the last", () => {
    const plan = planOf(
      plant({
        weeks: 4,
        items: [demandBased()],
        salesOrders: [sale(3, "2026-12-01"), sale(9, "2027-06-01")]
      }),
      "part"
    );
    expect(plan.rows).toHaveLength(4);
    expect(plan.rows.map((row) => row.orderDemand)).toEqual([3, 0, 0, 0]);
  });

  it("plans a BOM cycle as items with no components and names them", () => {
    const result = planScenario(
      plant({
        items: [
          demandBased({
            id: "a",
            replenishment: "Make",
            bom: [{ itemId: "b", quantity: 1 }]
          }),
          demandBased({
            id: "b",
            replenishment: "Make",
            bom: [{ itemId: "a", quantity: 1 }]
          })
        ],
        salesOrders: [sale(2, "2027-02-10", "a")]
      })
    );
    expect(result.cycleItemIds).toEqual(["a", "b"]);
  });

  it.each([0, Number.NaN, -3])(
    "still ends with a finite plan when a fixed reorder quantity is %s",
    (reorderQuantity) => {
      const plan = planOf(
        plant({
          items: [
            scenarioItem({
              id: "part",
              policy: {
                reorderingPolicy: "Fixed Reorder Quantity",
                reorderPoint: 5,
                reorderQuantity
              }
            })
          ],
          salesOrders: [sale(4, "2027-02-10")]
        }),
        "part"
      );
      expect(plan.plannedOrders.length).toBeLessThan(20);
      for (const order of plan.plannedOrders) {
        expect(order.quantity).toBeGreaterThan(0);
      }
    }
  );

  it.each([0, Number.NaN, -2, 2.7])(
    "plans at least one week when the scenario asks for %s",
    (weeks) => {
      expect(
        planScenario(plant({ weeks })).weeks.length
      ).toBeGreaterThanOrEqual(1);
    }
  );
});
