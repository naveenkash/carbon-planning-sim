// SPDX-License-Identifier: AGPL-3.0-only
import { useEffect } from "react";
import type { Game } from "./useGame.ts";
import type { Moves } from "./useMoves.ts";
import type { Playback } from "./usePlayback.ts";
import type { View } from "./useView.ts";

/** The keyboard: undo and redo, pause, stepping through the week, and Escape. */
export function useKeys(game: Game, view: View, moves: Moves, playback: Playback) {
  const { planning, playing, trail } = game;
  const { setAsking, setMenu, setPanels, setProductOpen, setWords } = view;
  const { goTo } = moves;
  const { hop, setPaused } = playback;
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.target instanceof HTMLElement && event.target.closest("input, textarea")) return;
      if (event.key === "h" || event.key === "H") setPanels((on) => !on);
      // Escape closes whatever is open on top: a station's menu, the Words and Products pages, the New run question.
      if (event.key === "Escape") {
        setMenu(null);
        setWords(false);
        setProductOpen(false);
        setAsking(false);
      }
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "z") {
        event.preventDefault();
        goTo(trail.at + (event.shiftKey ? 1 : -1));
      }
      if (playing) {
        if (event.key === " ") {
          event.preventDefault();
          setPaused((on) => !on);
        }
        if (event.key === "ArrowRight") hop(1);
        if (event.key === "ArrowLeft") hop(-1);
      } else if (planning) {
        if (event.key === "ArrowRight") goTo(trail.at + 1);
        if (event.key === "ArrowLeft") goTo(trail.at - 1);
      }
    };
    // A click anywhere else closes the station's menu.
    const onDown = (event: PointerEvent) => {
      if (!(event.target instanceof Element && event.target.closest(".pin"))) setMenu(null);
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("pointerdown", onDown);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("pointerdown", onDown);
    };
  }, [playing, planning, goTo, hop, trail.at]);
}

export type Keys = ReturnType<typeof useKeys>;
