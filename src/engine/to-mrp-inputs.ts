// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { planDemandForecast } from "@carbon/utils/planning-sizing";
import { parseDate } from "@internationalized/date";
import { buildOpenSupplyOrders } from "@carbon/planning/mrp/open-supply-orders.ts";
import type { PlanCompanyInputs } from "@carbon/planning/mrp/plan-company.ts";
import { planningWeeks } from "./planning-periods.ts";
import { planningPolicyRowOf } from "@carbon/planning/mrp/row-sizing.ts";
import { DEFAULT_LEAD_TIME_DAYS } from "@carbon/planning/mrp/supply-date.ts";
import {
  SCENARIO_COMPANY,
  SCENARIO_LOCATION,
  type Scenario
} from "./scenario.ts";

const locationId = SCENARIO_LOCATION;
const planningSegmentId = "";

/** The id of the planning week `index` weeks from the one that holds today. */
export function weekId(index: number): string {
  return `week${index}`;
}

/** The scenario's planning weeks, as MRP builds them (weeks start on Sunday). */
export function scenarioWeeks(
  scenario: Scenario
): { id: string; startDate: string; endDate: string }[] {
  const weeks = Math.max(1, Math.floor(Number(scenario.weeks)) || 1);
  return planningWeeks(parseDate(scenario.today), "Sunday", weeks).map(
    (week, index) => ({ id: weekId(index), ...week })
  );
}

/**
 * A scenario as the inputs of `planCompany`: the rows `runMrp` would load for
 * a company with one location, no projects and no planned orders yet.
 */
export function toMrpInputs(scenario: Scenario): PlanCompanyInputs {
  const periods = scenarioWeeks(scenario);
  const itemById = new Map(scenario.items.map((item) => [item.id, item]));
  // An order for an item the scenario no longer holds plans as MRP plans an
  // item with no replenishment row.
  const leadTimeOf = (itemId: string) =>
    itemById.get(itemId)?.leadTimeDays ?? DEFAULT_LEAD_TIME_DAYS;

  const purchaseOrderLines = scenario.purchaseOrders.map((line) => ({
    id: line.id,
    purchaseOrderId: line.id,
    itemId: line.itemId,
    locationId,
    planningSegmentId,
    status: "To Receive" as const,
    quantityToReceive: line.quantity,
    promisedDate: null,
    dueDate: line.dueDate,
    orderDate: null,
    leadTime: leadTimeOf(line.itemId),
    supplierId: null
  }));

  const productionLines = scenario.jobs.map((job) => ({
    id: job.id,
    itemId: job.itemId,
    locationId,
    planningSegmentId,
    quantityToReceive: job.quantity,
    dueDate: job.dueDate,
    deadlineType: job.deadlineType,
    leadTime: leadTimeOf(job.itemId)
  }));

  const jobMaterialLines = scenario.jobs.flatMap((job) => {
    const made = itemById.get(job.itemId);
    return (made?.bom ?? []).map((line) => ({
      jobId: job.id,
      itemId: line.itemId,
      locationId,
      planningSegmentId,
      dueDate: job.dueDate,
      leadTime: leadTimeOf(job.itemId),
      quantityPerParent: line.quantity,
      quantityToIssue:
        line.quantity * (job.quantity + (Number(job.scrapQuantity) || 0))
    }));
  });

  const planningPolicies = scenario.items.map((item) => ({
    ...planningPolicyRowOf({
      ...item.policy,
      leadTime: item.leadTimeDays
    }),
    itemId: item.id,
    locationId,
    active: true,
    itemTrackingType: "Inventory" as const,
    replenishmentSystem: item.replenishment,
    reorderingPolicy: item.policy.reorderingPolicy,
    planningTimeFenceDays: item.timeFenceDays
  }));

  return {
    companyId: SCENARIO_COMPANY,
    userId: SCENARIO_COMPANY,
    today: scenario.today,
    periods,
    locationIds: [locationId],
    consumptionWindow: { backwardPeriods: 4, forwardPeriods: 1 },
    salesOrderLines: scenario.salesOrders.map((line) => ({
      id: line.id,
      itemId: line.itemId,
      locationId,
      planningSegmentId,
      promisedDate: line.promisedDate,
      quantityToConsume: line.quantity,
      quantityToSend: line.quantity
    })),
    jobMaterialLines,
    productionLines,
    purchaseOrderLines,
    demandProjections: scenario.forecasts
      .filter((row) => row.week >= 0 && row.week < periods.length)
      .map((row, index) => ({
        id: `forecast${index}`,
        itemId: row.itemId,
        locationId,
        periodId: weekId(row.week),
        forecastQuantity: row.quantity
      })),
    forecastExcluded: planningPolicies.filter(
      (policy) => !planDemandForecast(policy.reorderingPolicy)
    ),
    items: scenario.items.map((item) => ({
      id: item.id,
      replenishmentSystem: item.replenishment
    })),
    replenishments: scenario.items.map((item) => ({
      itemId: item.id,
      leadTime: item.leadTimeDays
    })),
    supersessions: [],
    onHand: scenario.items.map((item) => ({
      itemId: item.id,
      locationId,
      quantityOnHand: item.onHand
    })),
    activeMethods: scenario.items
      .filter((item) => item.replenishment === "Make")
      .map((item) => ({ id: `method:${item.id}`, itemId: item.id })),
    materials: scenario.items.flatMap((item) =>
      item.replenishment === "Make"
        ? item.bom.map((line, index) => ({
            id: `material:${item.id}:${index}`,
            makeMethodId: `method:${item.id}`,
            materialMakeMethodId: null,
            itemId: line.itemId,
            quantity: line.quantity,
            methodType: "Pull from Inventory" as const
          }))
        : []
    ),
    existingDemandActuals: [],
    existingSupplyActuals: [],
    plannedOrderInputs: {
      planningPolicies,
      locationTimeFenceDays: new Map(),
      scrapRateByItem: new Map(
        scenario.items.map((item) => [item.id, Number(item.scrapRate) || 0])
      ),
      preferredSupplierByItem: new Map(),
      openSupplyOrders: buildOpenSupplyOrders({
        poLineRows: purchaseOrderLines,
        jobRows: productionLines,
        jobDetailsById: new Map(
          scenario.jobs.map((job) => [job.id, { status: "Ready" as const }])
        ),
        conversionFactorByLineId: new Map(),
        todayDate: scenario.today
      }),
      existingPlannedOrders: [],
      toleranceDays: scenario.rescheduleToleranceDays
    }
  };
}
