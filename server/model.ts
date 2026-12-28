// SPDX-License-Identifier: AGPL-3.0-only
// The one place the game talks to Claude, and the only place the API key is read (by the SDK, from the
// server's settings). It also holds what one plan may cost, and what to tell a player when a call fails.
import type Anthropic from "@anthropic-ai/sdk";
import { AnthropicError, APIError, AuthenticationError, RateLimitError } from "@anthropic-ai/sdk";
import type { Ask } from "../src/agent/agent.ts";

/** The model that plans. One name, so a change of model is one line. */
const MODEL = process.env.AGENT_MODEL || "claude-opus-5-6";

/**
 * The most one plan may read and write, in tokens, and the longest it may take. A usual week is about 100,000
 * read and 12,000 written in a minute and a half; a plan far past that has gone wrong or been led astray.
 */
const MOST_READ = 400_000;
const MOST_WRITTEN = 50_000;
export const MOST_SECONDS = 240;

/** Tokens one plan used: read fresh, read from the cache, and written. The server's log keeps it; no player sees it. */
export type Spent = { turns: number; fresh: number; cached: number; written: number };

/** Thrown when a plan has used all it may. */
class OverBudget extends Error {}

/** Reaches the model for the agent. Thinking stays on its default, which is adaptive on this model. */
export function asker(client: Anthropic, signal: AbortSignal, spent: Spent): Ask {
  return async ({ system, tools, messages }) => {
    if (spent.fresh + spent.cached >= MOST_READ || spent.written >= MOST_WRITTEN) throw new OverBudget();
    const message = await client.beta.messages
      .stream(
        {
          model: MODEL,
          max_tokens: 16_000,
          output_config: { effort: "medium" },
          // The briefing and the conversation so far are read from the cache on every turn after the first.
          cache_control: { type: "ephemeral" },
          // A request the model declines for policy reasons is answered by another model instead of failing.
          betas: ["server-side-fallback-2026-07-01"],
          fallbacks: "default",
          system,
          tools,
          messages
        },
        { signal }
      )
      .finalMessage();
    spent.turns++;
    spent.fresh += message.usage.input_tokens + (message.usage.cache_creation_input_tokens ?? 0);
    spent.cached += message.usage.cache_read_input_tokens ?? 0;
    spent.written += message.usage.output_tokens;
    return message;
  };
}

/** What to tell the player when planning stopped with an error. The cause itself goes to the server's log. */
export function whyFailed(error: unknown, tookTooLong: boolean): string {
  if (error instanceof OverBudget || tookTooLong)
    return "The agent took too long over this week. Ask again, or plan by the rules.";
  if (error instanceof AuthenticationError) return "The agent is not set up on this server.";
  if (error instanceof RateLimitError) return "The agent is busy. Try again in a minute.";
  if (error instanceof APIError) return "The agent could not be reached.";
  // An SDK error that is not from the API is one it raised before sending: no key to send with.
  if (error instanceof AnthropicError) return "The agent is not set up on this server.";
  return "The agent ran into a fault while planning.";
}
