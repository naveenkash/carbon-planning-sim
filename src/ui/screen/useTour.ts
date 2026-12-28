// SPDX-License-Identifier: AGPL-3.0-only
import { useEffect, useState } from "react";
import { COACH } from "../dialogs/Coach.tsx";
import { COACH_AT } from "./constants.ts";
import { GUIDED_KEY } from "./storage.ts";
import type { Game } from "./useGame.ts";
import type { Moves } from "./useMoves.ts";
import type { PlanData } from "./usePlanData.ts";
import type { View } from "./useView.ts";

/** The first-run tour: which step is showing and when a step counts as done. */
export function useTour(game: Game, data: PlanData, view: View, moves: Moves) {
  const { mode } = game;
  const { firstMake } = data;
  const { floorReady, planTab, setPlanTab } = view;
  const { applied } = moves;
  const [guide, setGuide] = useState<number | null>(() => {
    try {
      return localStorage.getItem(GUIDED_KEY) ? null : 0;
    } catch {
      return null;
    }
  });
  const closeGuide = () => {
    setGuide(null);
    try {
      localStorage.setItem(GUIDED_KEY, "1");
    } catch {
      // Without a store the guide only shows again next time.
    }
  };
  const coach = guide !== null ? (COACH[guide] ?? null) : null;
  const coachShown = floorReady && coach !== null && coach.when === mode;
  const coachDone =
    coachShown &&
    ((
      {
        "start-job": applied.some((entry) => entry.said.verb === "Started") || firstMake === null,
        jobs: planTab === "jobs",
        people: planTab === "people"
      } as Record<string, boolean>
    )[coach.id] ??
      false);
  const coachId = coach?.id ?? null;
  useEffect(() => {
    if (!coachDone) return;
    // A beat to see "Done" before the next step slides in.
    const timer = window.setTimeout(
      () => setGuide((index) => (index !== null && COACH[index]?.id === coachId ? index + 1 : index)),
      1100
    );
    return () => window.clearTimeout(timer);
  }, [coachDone, coachId]);
  useEffect(() => {
    // The tickets are on the Tickets page, so the steps about them open it.
    if (coachId === "start-job" || coachId === "order-parts") setPlanTab("materials");
    // The step about stock opens its page, so the player reads it instead of hunting for it.
    if (coachId === "stock") setPlanTab("stock");
  }, [coachId]);
  useEffect(() => {
    // The tour follows the screen: a week that is running or over has its own step.
    setGuide((index) => {
      const current = index === null ? null : COACH[index];
      if (index === null || !current || current.when === mode) return index;
      // Only ever forward: a step the player has passed does not come back.
      if (mode === "play") return Math.max(index, COACH_AT("watch"));
      if (mode === "debrief") return Math.max(index, COACH_AT("verdict"));
      // Back at planning with the tour's last steps unread: it is over.
      return null;
    });
  }, [mode, guide]);
  useEffect(() => {
    if (guide === null) {
      try {
        localStorage.setItem(GUIDED_KEY, "1");
      } catch {
        // Without a store the tour only shows again next time.
      }
    }
  }, [guide]);

  return { closeGuide, coach, coachDone, coachId, coachShown, guide, setGuide };
}

export type Tour = ReturnType<typeof useTour>;
