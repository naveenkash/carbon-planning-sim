// SPDX-License-Identifier: AGPL-3.0-only
// Plays runs with one planner and prints one JSON line per run. The evaluator starts several of these at once.
// Usage: node scripts/gym/run.mjs episode <planner> <spread> <seeds,comma-separated> [knobs as JSON]
import { KNOBS } from "../../src/game/advisor.ts";
import { score } from "../../src/game/economy.ts";
import { reset } from "../../src/game/env.ts";
import { advanceWeek } from "../../src/game/game.ts";
import { policy } from "./policies.ts";

const [, , , name = "routine", spread = "1", seeds = "1", knobsJson] = process.argv;
const knobs = { ...KNOBS, ...(knobsJson ? JSON.parse(knobsJson) : {}) };
const plan = policy(name, knobs);
for (const seed of seeds.split(",").map(Number)) {
  const started = performance.now();
  let state = reset(seed, { spread: Number(spread) });
  const kept: Record<string, number> = {};
  const gains: Record<string, number> = {};
  while (state.phase === "planning") {
    const planned = plan(state);
    for (const entry of planned.kept ?? []) {
      const kind = entry.name.split(" ")[0]!;
      kept[kind] = (kept[kind] ?? 0) + 1;
      gains[kind] = (gains[kind] ?? 0) + entry.gain;
      if (process.env.GYM_TRACE) console.error(`seed ${seed} week ${state.week}: ${entry.name} (+${entry.gain})`);
    }
    state = advanceWeek(planned.state);
  }
  const shipped = state.history.flatMap((report) => report.shipped);
  console.log(
    JSON.stringify({
      seed,
      score: score(state.cash, state.goodwill),
      cash: Math.round(state.cash),
      goodwill: state.goodwill,
      onTime: shipped.filter((order) => order.lateDays === 0).length,
      late: shipped.filter((order) => order.lateDays > 0).length,
      lost: state.history.reduce((sum, report) => sum + report.cancelled.length, 0),
      weeks: state.week,
      kept,
      gains,
      seconds: Math.round((performance.now() - started) / 100) / 10
    })
  );
}
