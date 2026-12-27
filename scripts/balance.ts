// SPDX-License-Identifier: AGPL-3.0-only
// Plays many seeded runs with fixed strategies and prints how each scores.
// Usage: pnpm balance [runs]
import { score, stars } from "../src/game/economy.ts";
import { addDays } from "../src/game/dates.ts";
import {
  advanceWeek,
  applyMove,
  currentPlan,
  newGame,
  releaseAllDue,
  weekSchedule
} from "../src/game/game.ts";
import type { GameState, Move } from "../src/game/types.ts";

type Strategy = (state: GameState) => GameState;

const play = (state: GameState, move: Move) => applyMove(state, move).state;

const releaseEverything: Strategy = (state) => {
  for (let guard = 0; guard < 80; guard++) {
    const order = currentPlan(state).items.flatMap((item) => item.plannedOrders)[0];
    if (!order) break;
    const next = applyMove(state, { type: "release", plannedOrderId: order.id });
    if (next.refused) break;
    state = next.state;
  }
  return state;
};

/** By the book, plus: add hours where jobs run late, and rush what a waiting customer needs. */
const careful: Strategy = (start) => {
  let state = start;
  // With customers already waiting, do not promise next Friday to a new one.
  const behind = state.orders.some(
    (o) => !state.newOrderIds.includes(o.id) && o.promisedDate < state.scenario.today
  );
  if (behind) {
    for (const order of state.orders) {
      if (
        state.newOrderIds.includes(order.id) &&
        order.promisedDate <= addDays(state.scenario.today, 11)
      ) {
        state = play(state, { type: "decline", orderId: order.id });
      }
    }
  }
  state = releaseAllDue(state);
  const lateJobs = (s: GameState) => weekSchedule(s).jobs.filter((job) => job.late).length;
  // Rush the job that makes what an overdue or due-now order is short of.
  const lastDay = addDays(state.scenario.today, 6);
  for (const order of state.orders.filter((o) => o.promisedDate <= lastDay)) {
    const have = state.scenario.items.find((i) => i.id === order.itemId)?.onHand ?? 0;
    if (have >= order.quantity) continue;
    const job = state.scenario.jobs.find(
      (j) => j.itemId === order.itemId && j.deadlineType !== "ASAP"
    );
    if (job && state.rushedThisWeek.length === 0) state = play(state, { type: "rush", jobId: job.id });
  }
  // Buy hours at the two bottlenecks, cheapest first, only while each shift
  // takes a job off the late list.
  for (const [stationId, shift] of [
    ["bench", "saturday"],
    ["welder", "saturday"],
    ["bench", "evening"],
    ["welder", "evening"]
  ] as const) {
    const before = lateJobs(state);
    if (before === 0 || state.cash < 500) break;
    const tried = play(state, { type: "overtime", stationId, shift });
    if (lateJobs(tried) < before) state = tried;
  }
  return state;
};

const strategies: Record<string, Strategy> = {
  // Never releases anything: ships only what is on the shelf.
  idle: (state) => state,
  // Releases every suggestion the moment MRP makes it.
  "release everything": releaseEverything,
  // Releases a suggestion only in the week MRP says to.
  "by the book": releaseAllDue,
  "careful": careful
};

const runs = Number(process.argv[2]) || 200;
for (const [name, strategy] of Object.entries(strategies)) {
  const scores: number[] = [];
  let late = 0;
  let onTime = 0;
  let cancelled = 0;
  let bankrupt = 0;
  let overdue = 0;
  const starCount = [0, 0, 0, 0];
  for (let seed = 1; seed <= runs; seed++) {
    let state = newGame(seed);
    while (state.phase === "planning") state = advanceWeek(strategy(state));
    scores.push(score(state.cash, state.goodwill));
    starCount[stars(state.cash, state.goodwill)]!++;
    overdue += state.orders.filter((o) => o.promisedDate < state.scenario.today).length;
    if (state.week < 8) bankrupt++;
    for (const report of state.history) {
      cancelled += report.cancelled.length;
      for (const shipped of report.shipped) {
        if (shipped.lateDays > 0) late++;
        else onTime++;
      }
    }
  }
  scores.sort((a, b) => a - b);
  const at = (q: number) => scores[Math.floor((scores.length - 1) * q)];
  console.log(
    `${name.padEnd(20)} p10 ${at(0.1)}  median ${at(0.5)}  p90 ${at(0.9)}  | per run: on time ${(onTime / runs).toFixed(1)}, late ${(late / runs).toFixed(1)}, cancelled ${(cancelled / runs).toFixed(1)}, overdue at end ${(overdue / runs).toFixed(1)}, bankrupt ${bankrupt} | stars 0-3: ${starCount.join("/")}`
  );
}
