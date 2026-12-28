// SPDX-License-Identifier: AGPL-3.0-only
// Plays runs with the planning agent and prints one JSON line per run, like `episode`. Every week planned
// spends credits on the Claude API, so this is never part of `gym:eval`.
// The agent is reached through the game's own endpoint, so the dev server must be running with a key.
// Usage: node scripts/gym/run.mjs agent <spread> <seeds,comma-separated> [endpoint]
import type { AgentEvent } from "../../src/agent/agent.ts";
import { askForPlan } from "../../src/agent/wire.ts";
import { score } from "../../src/game/economy.ts";
import { playMoves, reset } from "../../src/game/env.ts";
import { advanceWeek, releaseAllDue } from "../../src/game/game.ts";
import type { GameState, Move } from "../../src/game/types.ts";

const [, , , spread = "0", seeds = "1", endpoint = "http://localhost:5173/api/plan"] = process.argv;

/** One Monday planned by the agent: its moves, or null when it had no plan. */
async function ask(state: GameState): Promise<{ moves: Move[]; steps: number } | null> {
  const events: AgentEvent[] = [];
  for await (const event of askForPlan(endpoint, state)) events.push(event);
  const plan = events.find((event) => event.type === "plan");
  if (plan?.type !== "plan") {
    const failed = events.find((event) => event.type === "failed");
    console.error(`  no plan: ${failed?.type === "failed" ? failed.why : "no reason given"}`);
    return null;
  }
  return { moves: plan.moves, steps: events.filter((event) => event.type === "step").length };
}

for (const seed of seeds.split(",").map(Number)) {
  const started = performance.now();
  let state = reset(seed, { spread: Number(spread) });
  let byTheBook = 0;
  while (state.phase === "planning") {
    const week = state.week + 1;
    // One more try for a week the agent could not plan; after that the week is played by the book and counted.
    const plan = (await ask(state)) ?? (await ask(state));
    if (plan) {
      const played = playMoves(state, plan.moves);
      console.error(
        `seed ${seed} week ${week}: ${plan.moves.length} moves after ${plan.steps} checks (${plan.moves.map((move) => move.type).join(" ")})`
      );
      state = advanceWeek(played.state);
    } else {
      byTheBook++;
      state = advanceWeek(releaseAllDue(state));
    }
    console.error(`  score after week ${week}: ${score(state.cash, state.goodwill)}`);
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
      weeksByTheBook: byTheBook,
      seconds: Math.round((performance.now() - started) / 100) / 10
    })
  );
}
