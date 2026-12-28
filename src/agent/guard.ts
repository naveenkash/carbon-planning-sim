// SPDX-License-Identifier: AGPL-3.0-only
// What a browser may hand the agent as "a Monday". The server cannot know the run is real, so it holds it to
// the size and shape of one: everything in it is read by the model and paid for by the token, and the planner
// and scheduler run on it. A real run is well inside every number here.
import type { GameState } from "../game/types.ts";
import { RUN_WEEKS } from "../game/world.ts";

/** The longest text in a real run is a sentence of a week's report, about 140 characters. */
const MAX_TEXT = 240;
/** A real run holds a few thousand values. */
const MAX_VALUES = 30_000;
const MAX_DEPTH = 14;
/** A real run has at most about 20 of any of these. */
const MAX_OF = { orders: 80, jobs: 80, items: 24, purchaseOrders: 80 };

const list = (value: unknown): unknown[] | null => (Array.isArray(value) ? value : null);

/** Why this is not a Monday the agent will plan, or null when it may be one. The game's own rules check the rest. */
export function unfit(raw: unknown): string | null {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) return "not a run";
  const state = raw as Partial<GameState>;
  if (state.phase !== "planning") return "no week to plan";
  if (!Number.isInteger(state.week) || state.week! < 0 || state.week! >= RUN_WEEKS) return "no such week";
  if (!Number.isFinite(state.cash) || !Number.isFinite(state.goodwill)) return "no score";
  const scenario = state.scenario as Partial<GameState["scenario"]> | undefined;
  if (typeof scenario !== "object" || scenario === null) return "no workshop";
  const sizes: [string, unknown, number][] = [
    ["orders", state.orders, MAX_OF.orders],
    ["jobs", scenario.jobs, MAX_OF.jobs],
    ["items", scenario.items, MAX_OF.items],
    ["purchase orders", scenario.purchaseOrders, MAX_OF.purchaseOrders],
    ["weeks played", state.history, RUN_WEEKS]
  ];
  for (const [name, value, most] of sizes) {
    const entries = list(value);
    if (!entries) return `no ${name}`;
    if (entries.length > most) return `too many ${name}`;
  }

  let values = 0;
  const walk = (value: unknown, depth: number): string | null => {
    if (++values > MAX_VALUES) return "too much in it";
    if (typeof value === "string") return value.length > MAX_TEXT ? "text too long" : null;
    if (typeof value === "number") return Number.isFinite(value) ? null : "a number that is not one";
    if (typeof value !== "object" || value === null) return null;
    if (depth >= MAX_DEPTH) return "nested too deep";
    for (const [key, inner] of Object.entries(value)) {
      // A name the language itself gives meaning to has no place in a saved run.
      if (key === "__proto__" || key === "constructor" || key === "prototype") return "a name it may not use";
      if (key.length > MAX_TEXT) return "text too long";
      const fault = walk(inner, depth + 1);
      if (fault) return fault;
    }
    return null;
  };
  return walk(raw, 0);
}
