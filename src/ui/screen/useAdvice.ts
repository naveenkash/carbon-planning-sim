// SPDX-License-Identifier: AGPL-3.0-only
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { askForPlan } from "../../agent/wire.ts";
import { routine } from "../../game/advisor.ts";
import { explainMove } from "../../game/explain.ts";
import { applyMove, plannedCharges } from "../../game/game.ts";
import type { GameState, Move } from "../../game/types.ts";
import type { AdviceAnswer, AdviceAsk } from "./advice.worker.ts";
import { type AgentRun, nextRun, startRun } from "./agentRun.ts";
import type { Step } from "./trail.ts";
import type { Game } from "./useGame.ts";
import type { Moves } from "./useMoves.ts";
import type { View } from "./useView.ts";

/**
 * The plan for the week being planned, and who made it. The player asks the agent, which plans on the server
 * and tells the screen each thing it tries as it goes. If the agent cannot be reached, the game's own rules
 * can plan the week in its place.
 */
export function useAdvice(game: Game, view: View, moves: Moves) {
  const { planning, trail } = game;
  const { planWith } = moves;
  const monday = trail.base;

  // The agent's work on this Monday. A new Monday, or a second ask, stops the one before.
  const [run, setRun] = useState<AgentRun | null>(null);
  const calling = useRef<AbortController | null>(null);
  useEffect(() => () => calling.current?.abort(), [monday]);
  const agent = run?.monday === monday ? run : null;

  /** The Monday the player asked the game's own rules to plan, in the agent's place. */
  const [byRules, setByRules] = useState<GameState | null>(null);

  const askAgent = useCallback(() => {
    if (!planning || monday.phase !== "planning") return;
    calling.current?.abort();
    const call = new AbortController();
    calling.current = call;
    setRun(startRun(monday));
    setByRules(null);
    void (async () => {
      for await (const event of askForPlan("/api/plan", monday, call.signal)) {
        // A run that was stopped or replaced takes nothing more.
        setRun((old) => (!old || old.monday !== monday || call.signal.aborted ? old : nextRun(old, event)));
      }
    })();
  }, [monday, planning]);

  const stopAgent = useCallback(() => {
    calling.current?.abort();
    setRun(null);
  }, []);

  // The game's own planner, for a week the agent cannot plan: its rules at once, then a search for better.
  const rules = byRules === monday;
  const ruled = useMemo(() => (rules && monday.phase === "planning" ? routine(monday).moves : []), [monday, rules]);
  const [searched, setSearched] = useState<{ monday: GameState; moves: Move[] } | null>(null);
  const [failed, setFailed] = useState<GameState | null>(null);
  const asked = useRef(0);
  useEffect(() => {
    if (!planning || !rules || monday.phase !== "planning") return;
    let worker: Worker;
    try {
      worker = new Worker(new URL("./advice.worker.ts", import.meta.url), { type: "module" });
    } catch {
      setFailed(monday);
      return;
    }
    const id = ++asked.current;
    worker.addEventListener("message", (event: MessageEvent<AdviceAnswer>) => {
      if (event.data.id === id) setSearched({ monday, moves: event.data.moves });
    });
    // A search that cannot start or stops with a fault leaves the rules' plan.
    worker.addEventListener("error", () => setFailed(monday));
    const ask: AdviceAsk = { id, monday };
    // The empty list is what the worker takes ownership of: nothing.
    worker.postMessage(ask, []);
    return () => worker.terminate();
  }, [monday, planning, rules]);
  const found = searched?.monday === monday ? searched.moves : null;
  const planByRules = useCallback(() => {
    calling.current?.abort();
    setRun(null);
    setByRules(monday);
  }, [monday]);

  /** Who made the plan on the table: nobody yet, the agent, or the game's rules. */
  const adviceBy: "nobody" | "agent" | "rules" = rules ? "rules" : agent?.status === "done" ? "agent" : "nobody";
  const suggested = useMemo(
    () => (adviceBy === "rules" ? (found ?? ruled) : adviceBy === "agent" ? agent!.moves : []),
    [adviceBy, found, ruled, agent]
  );
  /** True while the rules' search is still looking for something better than the rules' plan. */
  const adviceImproving = planning && rules && found === null && failed !== monday;
  /** True while the week on the table is the suggestion, move for move. */
  const adviceTaken =
    suggested.length > 0 &&
    trail.at === trail.steps.length &&
    trail.steps.length === suggested.length &&
    trail.steps.every((step, i) => step.move === suggested[i]);

  // The Planner page lists the suggestion before it is taken.
  const adviceOpen = view.planTab === "planner" && monday.phase === "planning";
  /**
   * The suggestion played on a copy of this Monday: each move with what it would change and the agent's reason
   * for it, and the extra costs the week would carry. Nothing on the table moves.
   */
  const advicePreview = useMemo(() => {
    if (!adviceOpen || adviceBy === "nobody") return null;
    let at = monday;
    const steps: (Step & { why: string })[] = [];
    suggested.forEach((move, index) => {
      const result = applyMove(at, move);
      if (result.refused) return;
      const said = explainMove(at, result.state, move);
      steps.push({ move, said, state: result.state, why: (adviceBy === "agent" && agent?.whys[index]) || "" });
      at = result.state;
    });
    return { steps, fees: plannedCharges(at).reduce((sum, charge) => sum + charge.amount, 0) };
  }, [adviceOpen, adviceBy, monday, suggested, agent]);
  const takeAdvice = () => {
    if (suggested.length > 0 && !adviceTaken) planWith(suggested);
  };
  return {
    adviceBy,
    adviceImproving,
    advicePreview,
    adviceTaken,
    agent,
    askAgent,
    planByRules,
    stopAgent,
    suggested,
    takeAdvice
  };
}

export type Advice = ReturnType<typeof useAdvice>;
