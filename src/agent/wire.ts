// SPDX-License-Identifier: AGPL-3.0-only
// How the agent's work crosses from the server to whoever asked: one JSON object a line, as it happens.
// The server writes with `encodeEvent`; the screen and the gym read with `askForPlan`, so the three agree.
import type { GameState } from "../game/types.ts";
import type { AgentEvent } from "./agent.ts";

const UNREACHED = "The agent could not be reached.";

export const encodeEvent = (event: AgentEvent): string => `${JSON.stringify(event)}\n`;

/** The events in a response's body, each as soon as its line is whole. A last line that was cut off is dropped. */
export async function* readEvents(body: ReadableStream<Uint8Array>): AsyncGenerator<AgentEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let waiting = "";
  let step = await reader.read();
  while (!step.done) {
    waiting += decoder.decode(step.value, { stream: true });
    const lines = waiting.split("\n");
    waiting = lines.pop() ?? "";
    for (const line of lines) if (line.trim()) yield JSON.parse(line) as AgentEvent;
    step = await reader.read();
  }
}

/**
 * Asks the endpoint to plan a Monday and gives each thing the agent does. Whatever goes wrong, the last event
 * is a plan or a failure with words for the player, so a caller never has to guess how it ended. The one
 * exception is a caller that stopped the call itself: then it just ends.
 */
export async function* askForPlan(
  endpoint: string,
  monday: GameState,
  signal?: AbortSignal,
  send: typeof fetch = fetch
): AsyncGenerator<AgentEvent> {
  try {
    const response = await send(endpoint, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ state: monday }),
      signal
    });
    if (!response.ok || !response.body) {
      const said = (await response.json().catch(() => null)) as { why?: unknown } | null;
      yield { type: "failed", why: typeof said?.why === "string" ? said.why : UNREACHED };
      return;
    }
    for await (const event of readEvents(response.body)) {
      yield event;
      if (event.type === "plan" || event.type === "failed") return;
    }
    yield { type: "failed", why: "The agent stopped before it had a plan." };
  } catch {
    if (!signal?.aborted) yield { type: "failed", why: UNREACHED };
  }
}
