// SPDX-License-Identifier: AGPL-3.0-only
// The agent's endpoint. The browser sends a Monday; this checks who is asking and what they sent, plans the
// week with the agent, and streams back what the agent does. The model itself is reached in `model.ts`.
import Anthropic from "@anthropic-ai/sdk";
import { type AgentEvent, planWeek } from "../src/agent/agent.ts";
import { unfit } from "../src/agent/guard.ts";
import { brief } from "../src/agent/tools.ts";
import { encodeEvent } from "../src/agent/wire.ts";
import type { GameState } from "../src/game/types.ts";
import { createGate, fromAnotherSite, type Refusal, setting, visitorOf } from "./limits.ts";
import { asker, MOST_SECONDS, type Spent, whyFailed } from "./model.ts";

/** A saved run is under 50 kB, and what the model reads of it under 20 kB. Anything far larger is not a run. */
const MAX_BODY = 120_000;
const MAX_BRIEF = 40_000;

// Counted in memory, so it holds for one running copy of the server (see `createGate`).
const gate = createGate({
  visitorAnHour: setting(process.env.AGENT_PLANS_PER_HOUR, 8),
  visitorADay: setting(process.env.AGENT_PLANS_PER_VISITOR_PER_DAY, 24),
  everyoneADay: setting(process.env.AGENT_PLANS_PER_DAY, 200),
  visitorAtOnce: 2,
  everyoneAtOnce: setting(process.env.AGENT_PLANS_AT_ONCE, 4)
});

const TURNED_AWAY: Record<Refusal, string> = {
  "visitor-hour": "The agent has planned a lot of weeks for you this hour. Try again later, or plan by the rules.",
  "visitor-day": "The agent has planned all it can for you today. Try again tomorrow, or plan by the rules.",
  "everyone-day": "The agent has planned all it can today. Try again tomorrow, or plan by the rules.",
  "visitor-busy": "The agent is already planning a week for you.",
  "everyone-busy": "The agent is busy with other players. Try again in a minute."
};

/** The request's body as text, or null once it is longer than a run can be. It stops reading there. */
async function bodyOf(request: Request, most: number): Promise<string | null> {
  if (Number(request.headers.get("content-length")) > most) return null;
  if (!request.body) return "";
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  let step = await reader.read();
  while (!step.done) {
    size += step.value.byteLength;
    if (size > most) {
      await reader.cancel();
      return null;
    }
    chunks.push(step.value);
    step = await reader.read();
  }
  return Buffer.concat(chunks).toString("utf8");
}

const refuse = (status: number, why: string, headers: Record<string, string> = {}) =>
  Response.json(
    { type: "failed", why },
    { status, headers: { "cache-control": "no-store", "x-content-type-options": "nosniff", ...headers } }
  );

/**
 * Answers one request for a plan. `connection` is the address the request came from, for a server that knows
 * it; Vercel names the visitor in a header of its own instead.
 */
export async function handle(request: Request, connection?: string): Promise<Response> {
  // Everything that costs nothing to check comes first; the model is reached last.
  if (request.method !== "POST") return refuse(405, "Ask with POST.", { allow: "POST" });
  if (process.env.AGENT_OFF) return refuse(503, "The agent is switched off for now. Plan by the rules.");
  if (fromAnotherSite(request)) return refuse(403, "The agent plans only for the game itself.");
  // A page on another site cannot send JSON here without asking first, and it is never told yes.
  if (!/^application\/json\b/i.test(request.headers.get("content-type") ?? ""))
    return refuse(415, "Send the week as JSON.");

  const body = await bodyOf(request, MAX_BODY);
  if (body === null) return refuse(413, "That is too large to be a week of the game.");

  // Counted before the week is read: reading it runs the planner and the scheduler, which is work as well.
  const visitor = visitorOf(request.headers, connection, Boolean(process.env.VERCEL));
  const pass = gate.enter(visitor, Date.now());
  if (!pass.ok) {
    console.warn(`agent: turned away (${pass.why})`);
    return refuse(429, TURNED_AWAY[pass.why], { "retry-after": String(pass.retryAfterSeconds) });
  }

  let monday: GameState;
  try {
    const sent = (JSON.parse(body) as { state?: unknown } | null)?.state;
    const fault = unfit(sent);
    if (fault) throw new Error(fault);
    monday = sent as GameState;
    // Reading the week runs the planner and the scheduler on it: a state they cannot read is not a run.
    if (JSON.stringify(brief(monday)).length > MAX_BRIEF) throw new Error("too much to read");
  } catch {
    pass.leave();
    return refuse(400, "That is not a week of the game.");
  }

  let client: Anthropic;
  try {
    client = new Anthropic();
  } catch {
    pass.leave();
    return refuse(503, "The agent is not set up on this server.");
  }

  const encoder = new TextEncoder();
  const stopper = new AbortController();
  request.signal.addEventListener("abort", () => stopper.abort());
  let tookTooLong = false;
  const clock = setTimeout(() => {
    tookTooLong = true;
    stopper.abort();
  }, MOST_SECONDS * 1000);
  const done = () => {
    clearTimeout(clock);
    pass.leave();
  };
  const stream = new ReadableStream<Uint8Array>({
    async start(controller) {
      const send = (event: AgentEvent) => {
        try {
          controller.enqueue(encoder.encode(encodeEvent(event)));
        } catch {
          // Nobody is reading any more.
          stopper.abort();
        }
      };
      const spent: Spent = { turns: 0, fresh: 0, cached: 0, written: 0 };
      const began = Date.now();
      try {
        const end = await planWeek(asker(client, stopper.signal, spent), monday, {
          onEvent: send,
          stopped: () => stopper.signal.aborted
        });
        console.warn(
          `agent: week ${monday.week + 1} ${end.type} in ${Math.round((Date.now() - began) / 1000)}s, ${spent.turns} turns, tokens in ${spent.fresh} fresh + ${spent.cached} cached, out ${spent.written}`
        );
      } catch (error) {
        // What the player reads says what to do next; the cause goes to the server's log.
        console.error("agent:", error);
        send({ type: "failed", why: whyFailed(error, tookTooLong) });
      }
      done();
      controller.close();
    },
    cancel() {
      stopper.abort();
    }
  });
  return new Response(stream, {
    headers: {
      "content-type": "application/x-ndjson; charset=utf-8",
      "cache-control": "no-store",
      "x-content-type-options": "nosniff"
    }
  });
}
