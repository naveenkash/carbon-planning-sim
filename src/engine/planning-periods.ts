// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import {
  startOfPlanningWeek,
  type WeekStartDay
} from "@carbon/database/period";
import type { CalendarDate } from "@internationalized/date";

/**
 * The planning weeks MRP buckets demand and supply into: `weeks` whole weeks
 * from the start of the week that holds `today`.
 */
export function planningWeeks(
  today: CalendarDate,
  weekStartDay: WeekStartDay,
  weeks: number
): { startDate: string; endDate: string }[] {
  const periods: { startDate: string; endDate: string }[] = [];
  const start = startOfPlanningWeek(today, weekStartDay);
  const end = start.add({ weeks });
  let currentStart = start;
  while (currentStart.compare(end) < 0) {
    const periodEnd = currentStart.add({ days: 6 });
    periods.push({
      startDate: currentStart.toString(),
      endDate: periodEnd.toString()
    });
    currentStart = periodEnd.add({ days: 1 });
  }
  return periods;
}
