// SPDX-License-Identifier: AGPL-3.0-only
import { newGame } from "./game.ts";
import type { GameState } from "./types.ts";
import { RUN_WEEKS } from "./world.ts";

/** Stock low enough that the plan asks for parts to be made and bought. */
const LOW_STOCK: Record<string, number> = {
  "city-bike": 2,
  "cargo-bike": 0,
  frame: 4,
  "cargo-box": 1,
  wheel: 8,
  tube: 16,
  sheet: 4
};

/**
 * A run in full swing on its first Monday, for tests: low stock, a truck on
 * the road and a sales forecast, so the plan holds Make and Buy tickets at
 * once. A real run opens with far less (see `newGame`).
 */
export function busyShop(seed: number): GameState {
  const state = newGame(seed);
  return {
    ...state,
    nextPoNumber: 2,
    scenario: {
      ...state.scenario,
      items: state.scenario.items.map((item) => ({ ...item, onHand: LOW_STOCK[item.id] ?? item.onHand })),
      forecasts: Array.from({ length: RUN_WEEKS + 2 }, (_, i) => [
        { itemId: "city-bike", week: i + 1, quantity: 6 },
        { itemId: "cargo-bike", week: i + 1, quantity: 3 }
      ]).flat(),
      purchaseOrders: [{ id: "PO-1", itemId: "wheel", quantity: 8, dueDate: "2027-01-07" }]
    }
  };
}
