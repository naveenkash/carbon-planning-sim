// SPDX-License-Identifier: AGPL-3.0-only
// One run played a step at a time from the command line, so that an agent can plan a week, see what it earned
// and plan the next. The run is kept in a file between calls.
// Usage: pnpm gym play new [--seed 7] [--spread 1]   start a run and print its first Monday
//        pnpm gym play look                          print the Monday on the table
//        pnpm gym play suggest [--rules]             print the planner's moves for it (--rules: no search)
//        pnpm gym play step --moves '[...]'          play the moves and the week; print the reward and the next Monday
//        pnpm gym play step --suggested              play the planner's own moves
// Every command takes --file <path> for where the run is kept (default .gym/run.json).
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { advise, IN_GAME, routine } from "../../src/game/advisor.ts";
import { observe, reset, step, worth } from "../../src/game/env.ts";
import type { GameState, Move } from "../../src/game/types.ts";

const args = process.argv.slice(3);
const flag = (name: string) => {
  const at = args.indexOf(`--${name}`);
  return at >= 0 ? args[at + 1] : undefined;
};
const file = flag("file") ?? ".gym/run.json";
const load = (): GameState => JSON.parse(readFileSync(file, "utf8")) as GameState;
const save = (state: GameState) => {
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, JSON.stringify(state));
};
const print = (value: unknown) => console.log(JSON.stringify(value, null, 1));
const suggested = (state: GameState): Move[] =>
  args.includes("--rules") ? routine(state).moves : advise(state, IN_GAME).moves;

switch (args[0]) {
  case "new": {
    const state = reset(Number(flag("seed") ?? 1), { spread: Number(flag("spread") ?? 1) });
    save(state);
    print(observe(state));
    break;
  }
  case "look":
    print(observe(load()));
    break;
  case "suggest":
    print(suggested(load()));
    break;
  case "step": {
    const state = load();
    const moves = args.includes("--suggested") ? suggested(state) : (JSON.parse(flag("moves") ?? "[]") as Move[]);
    const result = step(state, moves);
    save(result.state);
    const report = result.report;
    print({
      reward: result.reward,
      done: result.done,
      score: worth(result.state),
      refused: result.refused,
      week: report && {
        headline: report.headline,
        shipped: report.shipped,
        cancelled: report.cancelled,
        completed: report.completed.map((job) => `${job.jobId} (${job.quantity})`),
        waiting: report.waiting,
        charges: report.charges
      },
      next: result.done ? null : observe(result.state)
    });
    break;
  }
  default:
    console.log("Commands: new, look, suggest, step. See the top of scripts/gym/play.ts.");
}
