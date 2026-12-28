// SPDX-License-Identifier: AGPL-3.0-only
// The planner's own week: what the same Monday gives when every ticket that is
// due is started on its day and nothing else is touched. It is a yardstick for
// the player's week, not a rule of the game.
import { advanceWeek, releaseAllDue } from "./game.ts";
import type { GameState, WeekReport } from "./types.ts";

export type WeekScore = { cash: number; onTime: number; late: number; cancelled: number; madeJobs: number };

/** What one week came to: cash gained or lost, orders shipped on time and late, orders lost, jobs finished. */
export function scoreOf(report: WeekReport, before: GameState, after: GameState): WeekScore {
  return {
    cash: Math.round((after.cash - before.cash) * 100) / 100,
    onTime: report.shipped.filter((order) => order.lateDays === 0).length,
    late: report.shipped.filter((order) => order.lateDays > 0).length,
    cancelled: report.cancelled.length,
    madeJobs: report.completed.length
  };
}

/**
 * The week the planner would have played from `monday`, the planning state
 * before any move of the player's. Call it only while the run is on.
 */
export function ghostWeek(monday: GameState): { score: WeekScore; report: WeekReport } {
  const after = advanceWeek(releaseAllDue(monday));
  const report = after.history[after.history.length - 1];
  if (monday.phase !== "planning" || !report || report.week !== monday.week) {
    throw new Error("The planner has no week to play: the run is over.");
  }
  return { score: scoreOf(report, monday, after), report };
}

const dollars = (value: number) => `$${Math.abs(Math.round(value)).toLocaleString("en-US")}`;
const orders = (n: number) => `${n} ${n === 1 ? "order" : "orders"}`;

/**
 * The player's week against the planner's, in one sentence that names the first
 * thing that differs: orders lost, then orders on time, then orders late, then
 * cash, then jobs finished.
 */
export function versusLine(you: WeekScore, ghost: WeekScore): { verdict: "ahead" | "level" | "behind"; text: string } {
  const lost = ghost.cancelled - you.cancelled;
  if (lost > 0) return { verdict: "ahead", text: `You kept ${orders(lost)} the planner would have lost.` };
  if (lost < 0) return { verdict: "behind", text: `You lost ${orders(-lost)} the planner would have kept.` };

  const onTime = you.onTime - ghost.onTime;
  if (onTime > 0)
    return {
      verdict: "ahead",
      text: `You shipped ${onTime} more ${onTime === 1 ? "order" : "orders"} on time than the planner would have.`
    };
  if (onTime < 0)
    return {
      verdict: "behind",
      text: `The planner would have shipped ${-onTime} more ${onTime === -1 ? "order" : "orders"} on time.`
    };

  const late = ghost.late - you.late;
  if (late > 0)
    return {
      verdict: "ahead",
      text: `You shipped ${late} fewer ${late === 1 ? "order" : "orders"} late than the planner would have.`
    };
  if (late < 0)
    return {
      verdict: "behind",
      text: `The planner would have shipped ${-late} fewer ${late === -1 ? "order" : "orders"} late.`
    };

  const cash = Math.round(you.cash) - Math.round(ghost.cash);
  if (cash > 0) return { verdict: "ahead", text: `You ended the week ${dollars(cash)} ahead of the planner.` };
  if (cash < 0) return { verdict: "behind", text: `The planner would have ended the week ${dollars(cash)} ahead.` };

  const made = you.madeJobs - ghost.madeJobs;
  if (made > 0)
    return {
      verdict: "ahead",
      text: `You finished ${made} more ${made === 1 ? "job" : "jobs"} than the planner would have.`
    };
  if (made < 0)
    return {
      verdict: "behind",
      text: `The planner would have finished ${-made} more ${made === -1 ? "job" : "jobs"}.`
    };

  return { verdict: "level", text: "You and the planner ended the week level." };
}
