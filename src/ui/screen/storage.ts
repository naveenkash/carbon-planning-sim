// SPDX-License-Identifier: AGPL-3.0-only
// What the browser keeps between visits: the run, the Monday it can go back to, and whether the tour was seen.
import { type Midweek } from "../../floor/story.ts";
import { newGame } from "../../game/game.ts";
import { type WeekScore } from "../../game/ghost.ts";
import type { GameState } from "../../game/types.ts";
import { RULES_VERSION } from "../../game/world.ts";

export const SAVE_KEY = "due-date:run";

export const GUIDED_KEY = "due-date:guided";

/** `left` is how many suggestions were due and unreleased when the last week ran: the result names them. */
export type Saved = {
  state: GameState;
  view: "plan" | "debrief";
  left?: number;
  /** What the planner alone would have made of the week that just ran. */
  ghost?: WeekScore;
  /** The changes made with the clock stopped in the week that just ran, for its story. */
  midweek?: Midweek[];
};

/** The week as it stood on Monday, before any move: what the planner's own week is played from. */
export const MONDAY_KEY = "due-date:monday";

export function loadMonday(): GameState | null {
  try {
    return JSON.parse(localStorage.getItem(MONDAY_KEY) ?? "null") as GameState | null;
  } catch {
    return null;
  }
}

export function seedFromUrl(): number | null {
  const raw = new URLSearchParams(window.location.search).get("seed");
  const seed = raw === null ? Number.NaN : Number(raw);
  return Number.isInteger(seed) && seed >= 0 && seed < 2 ** 31 ? seed : null;
}

export function load(): Saved | null {
  try {
    const saved = JSON.parse(localStorage.getItem(SAVE_KEY) ?? "null") as (Saved & { rules?: number }) | null;
    if (!saved?.state?.scenario?.today || !Array.isArray(saved.state.history)) return null;
    // A run saved by an older version of the rules cannot be carried on.
    if (saved.rules !== RULES_VERSION || typeof saved.state.nextJobNumber !== "number" || !saved.state.roster)
      return null;
    const wanted = seedFromUrl();
    return wanted !== null && wanted !== saved.state.seed ? null : saved;
  } catch {
    return null;
  }
}

export function start(seed: number): Saved {
  const url = new URL(window.location.href);
  url.searchParams.set("seed", String(seed));
  window.history.replaceState(null, "", url);
  return { state: newGame(seed), view: "plan" };
}

export const randomSeed = () => Math.floor(Math.random() * 1_000_000);
