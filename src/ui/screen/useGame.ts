// SPDX-License-Identifier: AGPL-3.0-only
import { useEffect, useRef, useState } from "react";
import { type FloorHandle } from "../../floor/Floor.tsx";
import { score, stars } from "../../game/economy.ts";
import type { GameState, WeekReport } from "../../game/types.ts";
import { RULES_VERSION, RUN_WEEKS } from "../../game/world.ts";
import { MONDAY_KEY, SAVE_KEY, Saved, load, loadMonday, randomSeed, seedFromUrl, start } from "./storage.ts";
import { Trail } from "./trail.ts";

/** The run itself: the saved game, this week's moves, the week being watched, and which of the three modes the screen is in. */
export function useGame() {
  const [saved, setSaved] = useState<Saved>(() => load() ?? start(seedFromUrl() ?? randomSeed()));
  const [trail, setTrail] = useState<Trail>(() => ({ base: saved.state, steps: [], at: 0 }));
  const [playing, setPlaying] = useState<WeekReport | null>(null);
  // While a week plays, the table still shows the Monday it started from.
  const [before, setBefore] = useState<GameState | null>(null);
  const state = playing && before ? before : saved.state;
  const [refused, setRefused] = useState<string | null>(null);
  const [monday, setMondayState] = useState<GameState | null>(loadMonday);
  const setMonday = (at: GameState) => {
    setMondayState(at);
    try {
      localStorage.setItem(MONDAY_KEY, JSON.stringify(at));
    } catch {
      // Without it the planner's week is played from the week as it stands at Run.
    }
  };
  const floor = useRef<FloorHandle>(null);
  useEffect(() => {
    try {
      localStorage.setItem(SAVE_KEY, JSON.stringify({ ...saved, rules: RULES_VERSION }));
    } catch {
      // A full or blocked store only costs the resume; the run goes on.
    }
  }, [saved]);
  const report = state.history.at(-1) ?? null;
  const planning = saved.view === "plan" && state.phase === "planning" && !playing;
  const debrief = saved.view === "debrief" && !playing && report !== null;
  const mode = playing ? "play" : debrief ? "debrief" : "plan";
  const over = state.phase === "over";
  const total = score(state.cash, state.goodwill);
  const won = stars(state.cash, state.goodwill);
  const weekNumber = Math.min(state.week + 1, RUN_WEEKS);

  return {
    before,
    debrief,
    floor,
    mode,
    monday,
    over,
    planning,
    playing,
    refused,
    report,
    saved,
    setBefore,
    setMonday,
    setPlaying,
    setRefused,
    setSaved,
    setTrail,
    state,
    total,
    trail,
    weekNumber,
    won
  };
}

export type Game = ReturnType<typeof useGame>;
