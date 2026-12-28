// SPDX-License-Identifier: AGPL-3.0-only
import type Anthropic from "@anthropic-ai/sdk";
import { describe, expect, it } from "vitest";
import { step } from "../game/env.ts";
import { currentPlan, newGame } from "../game/game.ts";
import type { GameState } from "../game/types.ts";
import { type AgentEvent, type Ask, MAX_TURNS, planWeek } from "./agent.ts";
import { readMove, readMoves } from "./moves.ts";
import { playAhead, tryPlan } from "./tools.ts";

type Message = Anthropic.Beta.Messages.BetaMessage;

/** A Monday with tickets due, a few weeks into a run played by the book. */
function monday(): GameState {
  let state = newGame(3);
  for (let week = 0; week < 3; week++) state = step(state, []).state;
  return state;
}
const dueTicket = (state: GameState) => currentPlan(state).items.flatMap((item) => item.plannedOrders)[0]!.id;

/** A model's turn that uses tools, or one that just stops. */
const turn = (calls: { name: string; input: unknown }[], stop: Message["stop_reason"] = "tool_use") =>
  ({
    stop_reason: stop,
    content: calls.map((call, index) => ({ type: "tool_use", id: `call-${index}`, name: call.name, input: call.input }))
  }) as unknown as Message;

/** A model that plays a script, and records what it was sent. */
function scripted(turns: Message[]) {
  const sent: Parameters<Ask>[0][] = [];
  const ask: Ask = async (request) => {
    sent.push(structuredClone(request));
    return turns[sent.length - 1] ?? turn([], "end_turn");
  };
  return { ask, sent };
}

describe("readMove", () => {
  it("takes nothing it does not know, and keeps no field it was not asked for", () => {
    expect(readMove({ type: "call", jobId: "x", day: null })).toMatch(/no move of type/);
    expect(readMove({ type: "policy", itemId: "wheel", change: {} })).toMatch(/no move of type/);
    expect(readMove({ type: "release", plannedOrderId: "t", cash: 1e9 })).toEqual({
      type: "release",
      plannedOrderId: "t"
    });
  });
  it("refuses a move whose fields are the wrong kind", () => {
    expect(readMove({ type: "assign", personId: "nobody", day: "week", stationId: "saw" })).toMatch(/assign needs/);
    expect(readMove({ type: "assign", personId: "asha", day: 5, stationId: "saw" })).toMatch(/assign needs/);
    expect(readMove({ type: "priority", jobId: "j", priority: 9 })).toMatch(/priority needs/);
    expect(readMove({ type: "overtime", stationId: "saw", shift: "night" })).toMatch(/overtime needs/);
    expect(readMoves("release everything").faults).toHaveLength(1);
  });
});

describe("the agent's tools", () => {
  it("try_plan reports a refused move and still tries the rest", () => {
    const state = monday();
    const tried = tryPlan(state, [
      { type: "release", plannedOrderId: "no-such-ticket" },
      { type: "overtime", stationId: "welder", shift: "evening" }
    ]);
    expect(tried.refused).toEqual([{ move: 1, why: expect.any(String) }]);
    expect(tried.changes.map((change) => change.move)).toEqual([2]);
    expect(tried.extraCostsThisWeek).toBeLessThan(0);
  });
  it("play_ahead draws the weeks ahead again, and a plan of no moves gains nothing", () => {
    const state = monday();
    const played = playAhead(state, [], 3);
    // With no moves, the plan and the week left alone are the same weeks.
    expect(played.averageGainOverWeekLeftAlone).toBe(0);
    // The two futures get different orders and luck, so over a few weeks they part ways.
    const [one, two] = played.futures.map((future) => future.scoreAfterEachWeek.withPlan);
    expect(one).not.toEqual(two);
  });
  it("play_ahead stops at the end of the run", () => {
    let state = newGame(3);
    while (state.week < 7) state = step(state, []).state;
    expect(playAhead(state, [], 3).futures[0]!.scoreAfterEachWeek.withPlan).toHaveLength(1);
  });
});

describe("planWeek", () => {
  it("hands over the plan the model submits, with its reasons", async () => {
    const state = monday();
    const ticket = dueTicket(state);
    const events: AgentEvent[] = [];
    const { ask, sent } = scripted([
      turn([
        {
          name: "try_plan",
          input: {
            note: "See what starting the first ticket does.",
            moves: [{ type: "release", plannedOrderId: ticket }]
          }
        }
      ]),
      turn([
        {
          name: "submit_plan",
          input: {
            summary: "Start what is due.",
            plan: [{ move: { type: "release", plannedOrderId: ticket }, why: "It is due." }]
          }
        }
      ])
    ]);
    const plan = await planWeek(ask, state, { onEvent: (event) => events.push(event) });
    expect(plan).toMatchObject({
      type: "plan",
      moves: [{ type: "release", plannedOrderId: ticket }],
      whys: ["It is due."]
    });
    expect(events.map((event) => event.type)).toEqual(["step", "found", "plan"]);
    // The second request carries the first tool's answer back to the model.
    expect(JSON.stringify(sent[1]!.messages.at(-1))).toContain("tool_result");
  });

  it("sends back a plan the game refuses, and does not hand it over", async () => {
    const state = monday();
    const { ask, sent } = scripted([
      turn([
        {
          name: "submit_plan",
          input: { summary: "x", plan: [{ move: { type: "release", plannedOrderId: "nope" }, why: "y" }] }
        }
      ]),
      turn([{ name: "submit_plan", input: { summary: "Nothing to do.", plan: [] } }])
    ]);
    const plan = await planWeek(ask, state);
    expect(plan).toMatchObject({ type: "plan", moves: [] });
    expect(JSON.stringify(sent[1]!.messages.at(-1))).toMatch(/not accepted.*is_error/);
  });

  it("runs no tool from a turn that was cut off", async () => {
    const state = monday();
    const events: AgentEvent[] = [];
    const { ask } = scripted([turn([{ name: "submit_plan", input: { summary: "x", plan: [] } }], "max_tokens")]);
    const plan = await planWeek(ask, state, { onEvent: (event) => events.push(event) });
    expect(plan.type).toBe("failed");
    expect(events.some((event) => event.type === "plan")).toBe(false);
  });

  it("asks once for the plan when the model stops without one, then gives up", async () => {
    const { ask, sent } = scripted([turn([], "end_turn"), turn([], "end_turn")]);
    expect((await planWeek(ask, monday())).type).toBe("failed");
    expect(sent).toHaveLength(2);
  });

  it("gives up after its turns are spent", async () => {
    const state = monday();
    const forever = Array.from({ length: MAX_TURNS + 5 }, () =>
      turn([{ name: "try_plan", input: { note: "Again.", moves: [] } }])
    );
    const { ask, sent } = scripted(forever);
    expect((await planWeek(ask, state)).type).toBe("failed");
    expect(sent).toHaveLength(MAX_TURNS);
    expect(JSON.stringify(sent.at(-1)!.messages.at(-1))).toContain("turn left");
  });

  it("stops when nobody is waiting", async () => {
    const { ask, sent } = scripted([]);
    expect((await planWeek(ask, monday(), { stopped: () => true })).type).toBe("failed");
    expect(sent).toHaveLength(0);
  });
});
