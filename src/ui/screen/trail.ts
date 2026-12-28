// SPDX-License-Identifier: AGPL-3.0-only
// The moves of the week being planned, kept in order so each can be undone, and how a move sounds and reads.
import { type Explanation } from "../../game/explain.ts";
import type { GameState, Move } from "../../game/types.ts";
import { type Cue } from "../../sound/sound.ts";

export type Dragging = "release" | "shift" | null;

/** One move of this week's planning, what it changed, and the state it left. */
export type Step = { move: Move; said: Explanation; state: GameState };

/** The week's moves in order. `at` moves are applied; the rest can be played forward again. */
export type Trail = { base: GameState; steps: Step[]; at: number };

/** How many effects of a change the panel shows before "Show more". */
export const SHORT_EFFECTS = 3;

/** What a move sounds like. The rest land with a soft thud. */
export const CUE_OF: Partial<Record<Move["type"], Cue>> = {
  release: "page",
  expedite: "truck",
  machine: "machine",
  decline: "fee"
};

export const TAB_OF: Partial<Record<Move["type"], "materials" | "jobs" | "people">> = {
  rush: "jobs",
  policy: "materials",
  deadline: "jobs",
  priority: "jobs",
  call: "jobs",
  assign: "people",
  machine: "people",
  train: "people",
  overtime: "people"
};

/** How a move reads at a glance: bad if it hurt something, good if it only helped. */
export const toneOf = (said: Explanation) =>
  said.effects.some((effect) => effect.tone === "bad")
    ? "bad"
    : said.effects.some((effect) => effect.tone === "good")
      ? "good"
      : "plain";
