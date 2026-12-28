// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { computeLowLevelCodes } from "@carbon/database/mrp-engine";
import { round } from "@carbon/database/precision";
import { planDemandForecast } from "@carbon/utils/planning-sizing";
import { itemLocationSegmentKey } from "@carbon/planning/mrp/open-supply-orders.ts";
import { planCompany } from "@carbon/planning/mrp/plan-company.ts";
import type {
  ChangeCandidate,
  PlanningActionType
} from "@carbon/planning/mrp/planning-action-types.ts";
import { SCENARIO_LOCATION, type Scenario } from "./scenario.ts";
import { scenarioWeeks, toMrpInputs, weekId } from "./to-mrp-inputs.ts";

export type PlanWeek = { id: string; startDate: string; endDate: string };

/** One item's flows in one planning week, and its stock at the week's end. */
export type ItemWeekRow = {
  /** Sales orders and job materials. */
  orderDemand: number;
  /** The forecast that no sales order or job consumed. */
  forecastDemand: number;
  /** What the planned Make orders of its parents need, in their release week. */
  dependentDemand: number;
  /** Open purchase orders and jobs, where they are dated today. */
  openSupply: number;
  /** The planned orders MRP dated in this week. */
  plannedSupply: number;
  /** Stock at the end of the week if every planned order is released. */
  projected: number;
};

export type PlannedOrderView = {
  id: string;
  itemId: string;
  type: "Make" | "Buy";
  quantity: number;
  /** Extra units a Make order starts to cover scrap. */
  scrapQuantity: number;
  /** The day to release it: the due date less the lead time. */
  releaseDate: string;
  dueDate: string;
  /** Index of the week it is due in. */
  week: number;
  /** True when the release day is already past: it cannot arrive on time. */
  isASAP: boolean;
  policyName: string | null;
  triggerValues: ChangeCandidate["triggerValues"];
};

/** What MRP asks the planner to do to an open purchase order or job. */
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
  /** 0 is a top-level item; a component is one deeper than its deepest parent. */
  lowLevelCode: number;
  rows: ItemWeekRow[];
  plannedOrders: PlannedOrderView[];
  messages: ChangeMessage[];
  /** Index of the first week the projection is below zero, or null. */
  firstShortWeek: number | null;
};

export type PlanResult = {
  weeks: PlanWeek[];
  /** In low-level-code order, the order MRP plans them in. */
  items: ItemPlan[];
  /** Items on a BOM cycle; MRP plans them as if they had no components. */
  cycleItemIds: string[];
};

/**
 * Plans a scenario with Carbon's MRP (`planCompany`) and lays the result out
 * per item and week. Nothing is stored: every call plans from scratch.
 */
export function planScenario(scenario: Scenario): PlanResult {
  const weeks = scenarioWeeks(scenario);
  const weekIndex = new Map(weeks.map((week, index) => [week.id, index]));
  const output = planCompany(toMrpInputs(scenario));

  const emptyRow = (): ItemWeekRow => ({
    orderDemand: 0,
    forecastDemand: 0,
    dependentDemand: 0,
    openSupply: 0,
    plannedSupply: 0,
    projected: 0
  });
  const rowsByItem = new Map(
    scenario.items.map((item) => [item.id, weeks.map(emptyRow)])
  );
  const add = (
    itemId: string,
    periodId: string,
    field: Exclude<keyof ItemWeekRow, "projected">,
    quantity: unknown
  ) => {
    const index = weekIndex.get(periodId);
    const row =
      index === undefined ? undefined : rowsByItem.get(itemId)?.[index];
    if (row) row[field] = round(row[field] + (Number(quantity) || 0), 4);
  };

  for (const row of output.demandActualUpserts) {
    add(row.itemId, row.periodId, "orderDemand", row.actualQuantity);
  }
  for (const row of output.demandForecastUpserts) {
    add(row.itemId, row.periodId, "dependentDemand", row.forecastQuantity);
  }
  // A forecast row is demand only for a policy that plans forecasts, and only
  // for the part the actuals around it did not consume.
  const plansForecast = new Set(
    scenario.items
      .filter((item) => planDemandForecast(item.policy.reorderingPolicy))
      .map((item) => item.id)
  );
  for (const row of scenario.forecasts) {
    if (!plansForecast.has(row.itemId)) continue;
    add(row.itemId, weekId(row.week), "forecastDemand", row.quantity);
  }
  for (const row of output.consumptionUpdates) {
    if (!plansForecast.has(row.itemId)) continue;
    add(row.itemId, row.periodId, "forecastDemand", -row.consumedQuantity);
  }
  for (const row of output.supplyActualUpserts) {
    add(row.itemId, row.periodId, "openSupply", row.actualQuantity);
  }
  for (const order of output.plannedOrders) {
    add(order.itemId, order.periodId, "plannedSupply", order.quantity);
  }

  const { llc } = computeLowLevelCodes(
    new Map(
      scenario.items
        .filter((item) => item.replenishment === "Make")
        .map((item) => [
          item.id,
          item.bom
            .filter((line) => Number(line.quantity) > 0)
            .map((line) => ({
              itemId: line.itemId,
              quantity: Number(line.quantity),
              methodType: "Pull from Inventory" as const
            }))
        ])
    )
  );

  const items = scenario.items.map((item): ItemPlan => {
    const rows = rowsByItem.get(item.id) ?? [];
    let stock = Number(item.onHand) || 0;
    let firstShortWeek: number | null = null;
    rows.forEach((row, index) => {
      stock = round(
        stock +
          row.openSupply +
          row.plannedSupply -
          row.orderDemand -
          row.forecastDemand -
          row.dependentDemand,
        4
      );
      row.projected = stock;
      if (stock < 0 && firstShortWeek === null) firstShortWeek = index;
    });

    const key = itemLocationSegmentKey(item.id, SCENARIO_LOCATION);
    const candidateByKey = new Map(
      (output.newSupplyByRow.get(key) ?? []).map((candidate) => [
        candidate.plannedOrderKey,
        candidate
      ])
    );

    return {
      itemId: item.id,
      lowLevelCode: llc.get(item.id) ?? 0,
      rows,
      firstShortWeek,
      plannedOrders: output.plannedOrders
        .filter((order) => order.itemId === item.id)
        .map((order) => ({
          id: order.naturalKey,
          itemId: order.itemId,
          type: order.orderType,
          quantity: order.quantity,
          scrapQuantity: order.scrapQuantity,
          releaseDate: order.releaseDate,
          dueDate: order.dueDate,
          week: weekIndex.get(order.periodId) ?? 0,
          isASAP: candidateByKey.get(order.naturalKey)?.isASAP ?? false,
          policyName: order.quantityTrace.policyName,
          triggerValues: order.quantityTrace.triggerValues
        })),
      messages: (output.documentChangeActionsByRow.get(key) ?? []).map(
        (action) => ({
          itemId: item.id,
          type: action.type,
          orderId: action.purchaseOrderLineId ?? action.jobId,
          quantity: action.suggestedQuantity,
          suggestedDate: action.suggestedDate,
          reason: action.reason
        })
      )
    };
  });

  return {
    weeks,
    items: items.sort((a, b) => a.lowLevelCode - b.lowLevelCode),
    cycleItemIds: [...output.cycleItemIds].sort()
  };
}
