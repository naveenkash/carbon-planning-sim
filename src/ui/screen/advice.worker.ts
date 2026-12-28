// SPDX-License-Identifier: AGPL-3.0-only
// The planner's suggestion is worked out here, off the page's own thread: it plays hundreds of weeks ahead,
// and the floor must keep moving while it does.
import { advise, IN_GAME } from "../../game/advisor.ts";
import type { GameState, Move } from "../../game/types.ts";

export type AdviceAsk = { id: number; monday: GameState };
export type AdviceAnswer = { id: number; moves: Move[] };

/** The longest the search may take. A crowded week has more to try than a player should wait for. */
const LONGEST_MS = 6000;

addEventListener("message", (event: MessageEvent<AdviceAsk>) => {
  const started = performance.now();
  const stop = () => performance.now() - started > LONGEST_MS;
  const answer: AdviceAnswer = { id: event.data.id, moves: advise(event.data.monday, { ...IN_GAME, stop }).moves };
  postMessage(answer);
});
