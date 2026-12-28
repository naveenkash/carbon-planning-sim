// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { newGame } from "../game/game.ts";
import type { AgentEvent } from "./agent.ts";
import { askForPlan, encodeEvent, readEvents } from "./wire.ts";

const STEP: AgentEvent = { type: "step", tool: "try_plan", note: "Trying — a plan" };
const FOUND: AgentEvent = { type: "found", text: "1 change: 0 jobs late." };
const PLAN: AgentEvent = { type: "plan", summary: "Leave it.", moves: [], whys: [] };

/** A body that arrives in the pieces given, wherever they fall. */
const body = (pieces: Uint8Array[]) =>
  new ReadableStream<Uint8Array>({
    start(controller) {
      for (const piece of pieces) controller.enqueue(piece);
      controller.close();
    }
  });
const bytes = (text: string) => new TextEncoder().encode(text);
const all = async (events: AsyncGenerator<AgentEvent>) => {
  const seen: AgentEvent[] = [];
  for await (const event of events) seen.push(event);
  return seen;
};
const answering = (response: Response | Error) =>
  (async () => {
    if (response instanceof Error) throw response;
    return response;
  }) as typeof fetch;

describe("the agent's events on the wire", () => {
  it("reads events whole when the network cuts them anywhere, even inside a character", async () => {
    const sent = bytes([STEP, FOUND, PLAN].map(encodeEvent).join(""));
    // The dash in the note is three bytes; cutting at every offset cuts inside it too.
    for (let cut = 1; cut < sent.length; cut++) {
      const seen = await all(readEvents(body([sent.slice(0, cut), sent.slice(cut)])));
      expect(seen).toEqual([STEP, FOUND, PLAN]);
    }
  });

  it("drops a last line that was cut off, and says the agent stopped", async () => {
    const cut = encodeEvent(STEP) + encodeEvent(PLAN).slice(0, 12);
    const seen = await all(askForPlan("/api/plan", newGame(1), undefined, answering(new Response(body([bytes(cut)])))));
    expect(seen).toEqual([STEP, { type: "failed", why: "The agent stopped before it had a plan." }]);
  });

  it("ends at the plan, whatever the server sends after it", async () => {
    const sent = [PLAN, STEP].map(encodeEvent).join("");
    const seen = await all(
      askForPlan("/api/plan", newGame(1), undefined, answering(new Response(body([bytes(sent)]))))
    );
    expect(seen).toEqual([PLAN]);
  });

  it("gives the server's own words for a refusal, and plain ones when it has none", async () => {
    const refused = Response.json({ type: "failed", why: "Try again tomorrow." }, { status: 429 });
    expect(await all(askForPlan("/api/plan", newGame(1), undefined, answering(refused)))).toEqual([
      { type: "failed", why: "Try again tomorrow." }
    ]);
    const broken = new Response("<html>502</html>", { status: 502 });
    expect(await all(askForPlan("/api/plan", newGame(1), undefined, answering(broken)))).toEqual([
      { type: "failed", why: "The agent could not be reached." }
    ]);
  });

  it("says the agent could not be reached when the call fails, and nothing when the caller stopped it", async () => {
    const down = answering(new TypeError("fetch failed"));
    expect(await all(askForPlan("/api/plan", newGame(1), undefined, down))).toEqual([
      { type: "failed", why: "The agent could not be reached." }
    ]);
    const stopped = new AbortController();
    stopped.abort();
    expect(await all(askForPlan("/api/plan", newGame(1), stopped.signal, down))).toEqual([]);
  });
});
