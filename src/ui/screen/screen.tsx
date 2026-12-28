// SPDX-License-Identifier: AGPL-3.0-only
import { createContext, useContext } from "react";
import { useAdvice } from "./useAdvice.ts";
import { useCustomerCalls } from "./useCustomerCalls.tsx";
import { useGame } from "./useGame.ts";
import { useKeys } from "./useKeys.ts";
import { useMoves } from "./useMoves.ts";
import { usePlanData } from "./usePlanData.ts";
import { usePlayback } from "./usePlayback.ts";
import { useResult } from "./useResult.tsx";
import { useTour } from "./useTour.ts";
import { useView } from "./useView.ts";

/**
 * Everything the screen knows and can do. Each hook holds one subject and takes the hooks before it,
 * so nothing reads a hook that comes later. `App` calls this once; each part of the screen reads it with `useScreen()`.
 */
export function useScreenState() {
  const game = useGame();
  const data = usePlanData(game);
  const calls = useCustomerCalls(game, data);
  const view = useView(game, data);
  const moves = useMoves(game, data, calls, view);
  const advice = useAdvice(game, view, moves);
  const playback = usePlayback(game, data, calls, view);
  const result = useResult(game, data, view);
  useKeys(game, view, moves, playback);
  const tour = useTour(game, data, view, moves);
  return { ...game, ...data, ...calls, ...view, ...moves, ...advice, ...playback, ...result, ...tour };
}

export type Screen = ReturnType<typeof useScreenState>;
export const ScreenContext = createContext<Screen | null>(null);

/** The screen's state, for any part drawn inside App. */
export function useScreen(): Screen {
  const screen = useContext(ScreenContext);
  if (!screen) throw new Error("useScreen is read outside App");
  return screen;
}
