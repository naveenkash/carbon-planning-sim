// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { toInstantMs } from "@carbon/planning/scheduling/date-utils.ts";
import { DEADLINE_PRIORITY } from "@carbon/planning/scheduling/priority-calculator.ts";

/** The columns of a job that decide when a location run schedules it. */
export type JobOrderRow = {
  id: string;
  deadlineType?: string | null;
  dueDate?: Date | string | null;
  priority?: number | null;
  createdAt?: Date | string | null;
};

/** The column that put one job ahead of another. */
export type JobOrderRule =
  | "deadlineType"
  | "dueDate"
  | "priority"
  | "createdAt"
  | "id";

const deadlineRank = (deadlineType: string | null | undefined): number =>
  DEADLINE_PRIORITY[deadlineType ?? "No Deadline"] ?? 3;

const asMs = (value: Date | string | null | undefined): number | null =>
  value == null ? null : toInstantMs(value);

/**
 * Orders two jobs for a location run, and names the column that decided it.
 * Deadline class leads, so an ASAP job with no due date heads the queue; then
 * due date (none last), priority, age and id. The earlier job claims capacity
 * first.
 *
 * @returns `order` below zero when `a` runs first; `rule` null for one job.
 */
export function jobOrder(
  a: JobOrderRow,
  b: JobOrderRow
): { order: number; rule: JobOrderRule | null } {
  const dr = deadlineRank(a.deadlineType) - deadlineRank(b.deadlineType);
  if (dr !== 0) return { order: dr, rule: "deadlineType" };
  const ad = asMs(a.dueDate);
  const bd = asMs(b.dueDate);
  if (ad !== null && bd !== null) {
    if (ad !== bd) return { order: ad - bd, rule: "dueDate" };
  } else if (ad !== null) {
    return { order: -1, rule: "dueDate" };
  } else if (bd !== null) {
    return { order: 1, rule: "dueDate" };
  }
  const ap = a.priority ?? 0;
  const bp = b.priority ?? 0;
  if (ap !== bp) return { order: ap - bp, rule: "priority" };
  const ac = asMs(a.createdAt) ?? 0;
  const bc = asMs(b.createdAt) ?? 0;
  if (ac !== bc) return { order: ac - bc, rule: "createdAt" };
  if (a.id === b.id) return { order: 0, rule: null };
  return { order: a.id < b.id ? -1 : 1, rule: "id" };
}

/** `jobOrder` as an `Array.prototype.sort` comparator. */
export function compareJobsForScheduling(
  a: JobOrderRow,
  b: JobOrderRow
): number {
  return jobOrder(a, b).order;
}
