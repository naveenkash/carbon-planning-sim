// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { fromAbsolute } from "@internationalized/date";
import { type LocalDay, localDayOf } from "@carbon/planning/scheduling/date-utils.ts";

// A timeline longer than this is a scenario gone wrong, not a schedule to draw.
const MAX_DAYS = 400;

/** The plant's wall clock at an instant: its day and its time, as HH:MM. */
export function plantTime(
  ms: number,
  timeZone: string
): { day: string; time: string } {
  const local = fromAbsolute(ms, timeZone);
  const two = (n: number) => String(n).padStart(2, "0");
  return {
    day: localDayOf(ms, timeZone).dateKey,
    time: `${two(local.hour)}:${two(local.minute)}`
  };
}

/**
 * Every plant day that overlaps [from, to), in order: the columns of a
 * timeline. A day is as long as the plant's clock makes it, so the day a
 * clock change falls on is 23 or 25 hours.
 */
export function plantDays(
  from: number,
  to: number,
  timeZone: string
): LocalDay[] {
  const days: LocalDay[] = [];
  let cursor = from;
  while (cursor < to && days.length < MAX_DAYS) {
    const day = localDayOf(cursor, timeZone);
    days.push(day);
    // A day that does not move the cursor on would never end the loop.
    cursor = Math.max(day.end, cursor + 1);
  }
  return days;
}
