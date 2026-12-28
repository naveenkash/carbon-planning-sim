// SPDX-License-Identifier: AGPL-3.0-only
// Workshops that differ a little from the usual one: other bills of material, routing hours, shelves, lead times
// and supplier packs. A plan that only works in one workshop has learned that workshop, not planning; these are
// what a planner is tried against.
import type { Scenario, ScenarioItem } from "@engine";
import { next, nextInt, pick, type Rng, rng } from "./rng.ts";
import { startingScenario } from "./world.ts";

/** How far a workshop may stray from the usual one. 0 is the usual workshop; 1 is the widest the game is tuned for. */
export type Spread = number;

const quarter = (hours: number) => Math.max(0.25, Math.round(hours * 4) / 4);

/**
 * A workshop drawn from `seed`. The items, stations and crew are the usual ones, so every rule of the game still
 * reads; what changes is how much each bike takes and how much is on hand to start with.
 */
export function randomWorld(seed: number, spread: Spread = 1): Scenario {
  const base = startingScenario();
  if (spread <= 0) return base;
  // Not the run's own stream: the same seed must deal the same orders in every workshop.
  let r: Rng = rng(Math.imul(seed | 0, 0x9e3779b1) ^ 0x5bd1e995);
  const between = (low: number, high: number): number => {
    let roll: number;
    [roll, r] = next(r);
    return low + roll * (high - low);
  };
  const scale = (width: number) => 1 + between(-width, width) * spread;
  const whole = (min: number, max: number): number => {
    let value: number;
    [value, r] = nextInt(r, min, max);
    return value;
  };
  const one = <T>(list: readonly T[]): T => {
    let value: T;
    [value, r] = pick(r, list);
    return value;
  };

  const items = base.items.map((item): ScenarioItem => {
    const routing = item.routing.map((step) => {
      const hours = quarter(step.laborTime * scale(0.25));
      return {
        ...step,
        laborTime: hours,
        machineTime: step.machineTime > 0 ? hours : 0,
        setupTime: step.setupTime > 0 ? quarter(step.setupTime * scale(0.5)) : 0
      };
    });
    const onHand = Math.max(0, Math.round(item.onHand * scale(0.4)));
    switch (item.id) {
      case "frame":
        return { ...item, routing, onHand, bom: [{ itemId: "tube", quantity: whole(3, 5) }] };
      case "cargo-box":
        return { ...item, routing, onHand, bom: [{ itemId: "sheet", quantity: whole(1, 3) }] };
      case "cargo-bike":
        return {
          ...item,
          routing,
          bom: item.bom.map((line) => (line.itemId === "wheel" ? { ...line, quantity: whole(2, 3) } : line))
        };
      case "wheel":
        return {
          ...item,
          onHand,
          leadTimeDays: one([5, 7, 7, 10]),
          policy: { ...item.policy, orderMultiple: one([2, 4, 6]), minimumOrderQuantity: one([4, 8, 12]) }
        };
      case "tube":
        return {
          ...item,
          onHand,
          leadTimeDays: one([5, 7, 7, 10]),
          policy: { ...item.policy, orderMultiple: one([6, 12, 24]) }
        };
      case "sheet":
        return {
          ...item,
          onHand,
          leadTimeDays: one([7, 10, 14, 14]),
          policy: { ...item.policy, minimumOrderQuantity: one([4, 6, 10]) }
        };
      default:
        return { ...item, routing, onHand };
    }
  });
  return { ...base, items };
}
