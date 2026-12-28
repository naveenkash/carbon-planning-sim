// SPDX-License-Identifier: AGPL-3.0-only
// The planning agent: Claude reads a Monday, tries plans with its tools until it has one it stands behind,
// and hands it over. The loop is here; the model is reached through `ask`, so a test can stand in for it.
import type Anthropic from "@anthropic-ai/sdk";
import { playMoves } from "../game/env.ts";
import type { GameState, Move } from "../game/types.ts";
import { MOVE_SCHEMA, readMove, readMoves } from "./moves.ts";
import { SYSTEM, toolDefinitions } from "./prompt.ts";
import { brief, playAhead, tryPlan } from "./tools.ts";

type BetaTool = Anthropic.Beta.Messages.BetaTool;
type BetaMessage = Anthropic.Beta.Messages.BetaMessage;
type BetaMessageParam = Anthropic.Beta.Messages.BetaMessageParam;
type BetaToolUseBlock = Anthropic.Beta.Messages.BetaToolUseBlock;
type BetaContentBlockParam = Anthropic.Beta.Messages.BetaContentBlockParam;

/** One request to the model: the conversation so far in, its next message out. */
export type Ask = (request: {
  system: string;
  tools: BetaTool[];
  messages: BetaMessageParam[];
}) => Promise<BetaMessage>;

/** What the agent says as it works. The screen shows these as they come. */
export type AgentEvent =
  /** It is about to use a tool, and why, in its own words. */
  | { type: "step"; tool: "try_plan" | "play_ahead"; note: string }
  /** What the tool found, in one line. */
  | { type: "found"; text: string }
  | { type: "plan"; summary: string; moves: Move[]; whys: string[] }
  | { type: "failed"; why: string };

export type AgentOptions = {
  onEvent?: (event: AgentEvent) => void;
  /** True once nobody is waiting for the plan. */
  stopped?: () => boolean;
};

/** The model gets this many turns. A plan not handed over by then is asked for once more, then given up. */
export const MAX_TURNS = 14;

const money = (value: number) => `${value < 0 ? "−" : ""}$${Math.abs(Math.round(value)).toLocaleString("en-US")}`;
const record = (value: unknown): Record<string, unknown> =>
  typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};
const sentence = (value: unknown, fallback: string, most = 400) =>
  typeof value === "string" && value.trim() ? value.trim().slice(0, most) : fallback;

/** Plans one Monday. It resolves with the plan, or with why there is none; it does not throw for a model's mistake. */
export async function planWeek(
  ask: Ask,
  monday: GameState,
  options: AgentOptions = {}
): Promise<Extract<AgentEvent, { type: "plan" | "failed" }>> {
  const say = (event: AgentEvent) => options.onEvent?.(event);
  const end = (event: Extract<AgentEvent, { type: "plan" | "failed" }>) => {
    say(event);
    return event;
  };
  const tools = toolDefinitions(MOVE_SCHEMA) as BetaTool[];
  const messages: BetaMessageParam[] = [
    {
      role: "user",
      content: `Plan this week. Here is the Monday as the game has it:\n\n${JSON.stringify(brief(monday))}`
    }
  ];
  let reminded = false;

  for (let turn = 0; turn < MAX_TURNS; turn++) {
    if (options.stopped?.()) return end({ type: "failed", why: "Stopped." });
    const message = await ask({ system: SYSTEM, tools, messages });
    const calls = message.content.filter((block): block is BetaToolUseBlock => block.type === "tool_use");

    // Only a turn that stopped to use a tool has calls that are whole. Anything else is not run.
    if (message.stop_reason !== "tool_use" || calls.length === 0) {
      if (message.stop_reason === "refusal")
        return end({ type: "failed", why: "The model declined to plan this week." });
      if (message.stop_reason === "end_turn" && !reminded) {
        reminded = true;
        messages.push({ role: "assistant", content: message.content });
        messages.push({ role: "user", content: "Hand over the plan now by calling submit_plan." });
        continue;
      }
      return end({ type: "failed", why: `The agent stopped without a plan (${message.stop_reason ?? "no reason"}).` });
    }

    messages.push({ role: "assistant", content: message.content });
    const results: BetaContentBlockParam[] = [];
    const left = MAX_TURNS - turn - 1;
    const answer = (call: BetaToolUseBlock, body: unknown, isError = false) =>
      results.push({
        type: "tool_result",
        tool_use_id: call.id,
        content: JSON.stringify(body),
        ...(isError ? { is_error: true } : {})
      });

    for (const call of calls) {
      const input = record(call.input);
      if (call.name === "submit_plan") {
        const entries = Array.isArray(input.plan) ? input.plan.map(record) : null;
        if (!entries || entries.length > 60) {
          answer(call, { error: "plan must be a list of at most 60 {move, why}." }, true);
          continue;
        }
        const read = entries.map((entry) => readMove(entry.move));
        const faults = read.flatMap((move, index) => (typeof move === "string" ? [`Move ${index + 1}: ${move}`] : []));
        const moves = read.filter((move): move is Move => typeof move !== "string");
        const refused = faults.length === 0 ? playMoves(monday, moves).refused : [];
        if (faults.length > 0 || refused.length > 0) {
          answer(
            call,
            {
              error: "The plan was not accepted. Fix it and submit again.",
              faults,
              refused: refused.map((refusal) => ({ move: refusal.move, why: refusal.why }))
            },
            true
          );
          continue;
        }
        return end({
          type: "plan",
          summary: sentence(input.summary, "The agent's plan for this week.", 900),
          moves,
          whys: entries.map((entry) => sentence(entry.why, ""))
        });
      }

      if (call.name !== "try_plan" && call.name !== "play_ahead") {
        answer(call, { error: `There is no tool called ${call.name}.` }, true);
        continue;
      }
      const { moves, faults } = readMoves(input.moves);
      if (faults.length > 0) {
        answer(call, { error: "Some moves could not be read.", faults }, true);
        continue;
      }
      say({ type: "step", tool: call.name, note: sentence(input.note, "Checking a plan.") });
      if (call.name === "try_plan") {
        const tried = tryPlan(monday, moves);
        const late = tried.jobs.filter((job) => job.late).length;
        say({
          type: "found",
          text: `${tried.changes.length} ${tried.changes.length === 1 ? "change" : "changes"}${tried.refused.length > 0 ? `, ${tried.refused.length} refused` : ""}: ${late} ${late === 1 ? "job" : "jobs"} late, extra costs ${money(tried.extraCostsThisWeek)}.`
        });
        answer(call, tried);
      } else {
        const played = playAhead(monday, moves, Number(input.weeks));
        const gain = played.averageGainOverWeekLeftAlone;
        say({
          type: "found",
          text: `After ${played.weeksPlayed} ${played.weeksPlayed === 1 ? "week" : "weeks"}: ${gain >= 0 ? "+" : "−"}${Math.abs(gain).toLocaleString("en-US")} points against leaving the week alone.`
        });
        answer(call, played);
      }
    }
    if (left <= 2) {
      results.push({
        type: "text",
        text: `You have ${left} ${left === 1 ? "turn" : "turns"} left. Call submit_plan with the best plan you have.`
      });
    }
    messages.push({ role: "user", content: results });
  }
  return end({ type: "failed", why: "The agent ran out of turns before it settled on a plan." });
}
