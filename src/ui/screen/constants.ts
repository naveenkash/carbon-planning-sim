// SPDX-License-Identifier: AGPL-3.0-only
// Fixed lists the screen reads.
import { type StockGroup } from "../../game/stock.ts";
import { CREW } from "../../game/world.ts";
import { COACH } from "../dialogs/Coach.tsx";

export const SPEEDS = [0.5, 1, 2, 4];

export const TIPS = [
  "Carbon’s planner read your orders and your stock, and wrote a ticket for each thing to make or buy. Press Start job or Order parts on the ones marked “Do it now”. Nothing happens until you do.",
  "Each station works on the job that is due first. Rushing a job puts it at the front, and every job behind it finishes later.",
  "New this week: a sales forecast. The planner now also plans for bikes it expects customers to order, so there are more tickets. Making ahead is how you ship orders that leave too little time.",
  "Too much work for one station? Drag Saturday or Evenings onto it to open it longer."
];

export const DEFAULT_TIP =
  "Do the tickets marked “Do it now”, add hours where a station has too much work, then run the week. Every change you make is explained here.";

export const STOCK_GROUPS: [StockGroup, string][] = [
  ["sell", "You sell"],
  ["make", "You make"],
  ["buy", "You buy"]
];

export const COACH_AT = (id: string) => COACH.findIndex((step) => step.id === id);

/** The crew by name, in a fixed order: each keeps the same figure on the floor. */
export const CAST = CREW.map((person) => person.name);

/** What a customer speaks about on the front page, when more than one thing happened to them in a week. */
export const WORST_FIRST = ["cancelled", "late", "shipped"] as const;
