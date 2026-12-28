// SPDX-License-Identifier: AGPL-3.0-only
// What the agent can do besides think: read the week, try a plan on a copy of it, and play weeks ahead.
// Each tool answers with facts from the game; none of them says what to do.
import { hoursWaiting } from "../game/advisor.ts";
import { addDays } from "../game/dates.ts";
import { observe, playMoves, unseen, worth } from "../game/env.ts";
import { explainMove } from "../game/explain.ts";
import { advanceWeek, applyMove, currentPlan, plannedCharges, releaseAllDue, weekSchedule } from "../game/game.ts";
import type { GameState, Move, WeekReport } from "../game/types.ts";

const round = (value: number) => Math.round(value);

/** The Monday as the agent first reads it. */
export function brief(monday: GameState) {
  return { ...observe(monday), hoursOfWorkWaiting: hoursWaiting(monday) };
}

/** A plan tried on a copy of the week: what each move changed, and how the week's schedule then stands. */
export function tryPlan(monday: GameState, moves: readonly Move[]) {
  let at = monday;
  const refused: { move: number; why: string }[] = [];
  const changes: { move: number; did: string; effects: string[] }[] = [];
  moves.forEach((move, index) => {
    const result = applyMove(at, move);
    if (result.refused) {
      refused.push({ move: index + 1, why: result.refused });
      return;
    }
    const said = explainMove(at, result.state, move);
    changes.push({
      move: index + 1,
      did: `${said.verb}: ${said.title}`,
      effects: said.effects
        .slice(0, 5)
        .map(
          (effect) =>
            `${effect.label}: ${effect.text}${effect.was === undefined ? "" : ` (was ${effect.was})`}${effect.tone === "plain" ? "" : ` [${effect.tone}]`}`
        )
    });
    at = result.state;
  });
  const lastDay = addDays(at.scenario.today, 6);
  return {
    refused,
    changes,
    extraCostsThisWeek: round(plannedCharges(at).reduce((sum, charge) => sum + charge.amount, 0)),
    jobs: weekSchedule(at).jobs.map((view) => {
      const job = at.scenario.jobs.find((entry) => entry.id === view.jobId);
      return { id: view.jobId, due: job?.dueDate, finishes: view.projectedFinishDay, late: view.late };
    }),
    ticketsDueAndNotDone: currentPlan(at)
      .items.flatMap((item) => item.plannedOrders)
      .filter((ticket) => ticket.releaseDate <= lastDay)
      .map((ticket) => ticket.id),
    hoursOfWorkWaiting: hoursWaiting(at)
  };
}

const digest = (report: WeekReport | null) =>
  report && {
    headline: report.headline,
    shipped: report.shipped.map((s) => ({ order: s.orderId, lateDays: s.lateDays, paid: round(s.paid) })),
    cancelled: report.cancelled.map((c) => c.orderId),
    jobsWaitingForParts: report.waiting,
    brokenDown: report.down?.stationId ?? null,
    charges: report.charges.map((charge) => ({ what: charge.label, amount: round(charge.amount) }))
  };

/** How many ways the weeks ahead are drawn for one look. */
const FUTURES = 2;

/**
 * Plays the week with a plan, then up to two more weeks, on futures drawn again from this Monday: other orders
 * arrive and other things break than in the run itself, so nothing of the real weeks to come can be read here.
 * The later weeks are played with no planning beyond doing every ticket that is due, for the plan and for the
 * week left alone, so the two scores differ only by the plan.
 */
export function playAhead(monday: GameState, moves: readonly Move[], weeks: number) {
  const span = Math.max(1, Math.min(3, Math.floor(weeks) || 1));
  const run = (start: GameState, first: readonly Move[]) => {
    let state = advanceWeek(playMoves(start, first).state);
    const firstWeek = state.history.at(-1) ?? null;
    const scores = [worth(state)];
    for (let week = 1; week < span && state.phase === "planning"; week++) {
      state = advanceWeek(releaseAllDue(state));
      scores.push(worth(state));
    }
    return { state, firstWeek, scores };
  };
  const futures = Array.from({ length: FUTURES }, (_, salt) => {
    const future = unseen(monday, salt);
    const planned = run(future, moves);
    const alone = run(future, []);
    return {
      scoreAfterEachWeek: { withPlan: planned.scores, weekLeftAlone: alone.scores },
      gain: planned.scores.at(-1)! - alone.scores.at(-1)!,
      cashAndGoodwillWithPlan: { cash: round(planned.state.cash), goodwill: planned.state.goodwill },
      thisWeekWithPlan: digest(planned.firstWeek)
    };
  });
  return {
    scoreNow: worth(monday),
    weeksPlayed: span,
    averageGainOverWeekLeftAlone: round(futures.reduce((sum, future) => sum + future.gain, 0) / futures.length),
    futures,
    refused: playMoves(monday, moves).refused.map((refusal) => refusal.why)
  };
}
