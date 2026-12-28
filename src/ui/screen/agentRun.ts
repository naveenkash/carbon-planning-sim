// SPDX-License-Identifier: AGPL-3.0-only
// The agent's work on one Monday as the screen holds it, and how each thing the agent says changes it.
import type { AgentEvent } from "../../agent/agent.ts";
import type { GameState, Move } from "../../game/types.ts";

/** One thing the agent did while planning: what it set out to check, and what it found. */
export type AgentStep = { note: string; found: string | null };

export type AgentRun = {
  monday: GameState;
  status: "working" | "done" | "failed";
  steps: AgentStep[];
  summary: string;
  moves: Move[];
  whys: string[];
  error: string | null;
};

export const startRun = (monday: GameState): AgentRun => ({
  monday,
  status: "working",
  steps: [],
  summary: "",
  moves: [],
  whys: [],
  error: null
});

export function nextRun(run: AgentRun, event: AgentEvent): AgentRun {
  switch (event.type) {
    case "step":
      return { ...run, steps: [...run.steps, { note: event.note, found: null }] };
    case "found":
      // What was found belongs to the step asked last.
      return {
        ...run,
        steps: run.steps.map((step, i) => (i === run.steps.length - 1 ? { ...step, found: event.text } : step))
      };
    case "plan":
      return { ...run, status: "done", summary: event.summary, moves: event.moves, whys: event.whys };
    case "failed":
      return { ...run, status: "failed", error: event.why };
  }
}
