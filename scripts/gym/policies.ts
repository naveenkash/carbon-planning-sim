// SPDX-License-Identifier: AGPL-3.0-only
// The planners the gym can play a run with, by name.
import { advise, KNOBS, type Knobs, routine } from "../../src/game/advisor.ts";
import { releaseAllDue } from "../../src/game/game.ts";
import type { GameState, Move } from "../../src/game/types.ts";

export type Policy = (state: GameState) => {
  state: GameState;
  kept?: { name: string; gain: number }[];
  moves?: Move[];
};

export function policy(name: string, knobs: Knobs = KNOBS): Policy {
  const [kind, ...args] = name.split(":");
  switch (kind) {
    case "book":
      return (state) => ({ state: releaseAllDue(state) });
    case "routine":
      return (state) => routine(state, knobs);
    case "search": {
      const [horizon, samples, threshold] = args.map(Number);
      return (state) =>
        advise(state, { knobs, horizon: horizon || undefined, samples: samples || undefined, threshold });
    }
    default:
      throw new Error(`No planner is called ${name}`);
  }
}
