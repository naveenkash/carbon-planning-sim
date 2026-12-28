// SPDX-License-Identifier: AGPL-3.0-only
// The game as an environment a planner can be trained in: start a run, look, play a week's moves, get a reward.
// It adds no rule of its own; every number comes from the game.
import { addDays } from "./dates.ts";
import { score } from "./economy.ts";
import { advanceWeek, applyMove, crewAt, currentPlan, newGameIn, places, weekSchedule } from "./game.ts";
import { rng } from "./rng.ts";
import type { GameState, Move, WeekReport } from "./types.ts";
import { CREW, RUN_WEEKS } from "./world.ts";
import { randomWorld } from "./worlds.ts";

export type EnvOptions = {
  /** How far the workshop strays from the usual one: 0 is the usual workshop, 1 the widest. */
  spread?: number;
};

/** A new run in the workshop drawn from the same seed. */
export function reset(seed: number, options: EnvOptions = {}): GameState {
  return newGameIn(seed, randomWorld(seed, options.spread ?? 1));
}

/** What a run is worth as it stands. The reward of a week is how much this grew. */
export const worth = (state: GameState): number => score(state.cash, state.goodwill);

export type Refusal = { move: Move; why: string };

/** Plays moves in order, each from the state the one before it left. A refused move is skipped and reported. */
export function playMoves(state: GameState, moves: readonly Move[]): { state: GameState; refused: Refusal[] } {
  const refused: Refusal[] = [];
  for (const move of moves) {
    const result = applyMove(state, move);
    if (result.refused) refused.push({ move, why: result.refused });
    else state = result.state;
  }
  return { state, refused };
}

export type StepResult = {
  /** The next Monday, with its new orders dealt. */
  state: GameState;
  reward: number;
  done: boolean;
  refused: Refusal[];
  report: WeekReport | null;
};

/** One step of the environment: the week's moves, then the week itself. */
export function step(state: GameState, moves: readonly Move[]): StepResult {
  const planned = playMoves(state, moves);
  const after = advanceWeek(planned.state);
  return {
    state: after,
    reward: worth(after) - worth(state),
    done: after.phase === "over",
    refused: planned.refused,
    report: after.history.at(-1) ?? null
  };
}

/**
 * The same Monday with another future: the orders and luck of the coming weeks are drawn again.
 * A planner that tries a week out must do it on this, or it would be reading next week's cards.
 */
export function unseen(state: GameState, salt: number): GameState {
  // From the run's seed and week, not from its stream: nothing of the cards to come can leak into the draw.
  const mixed = Math.imul(state.seed ^ 0x85ebca6b, 0xc2b2ae35) + Math.imul(state.week + 1, 0x165667b1);
  return { ...state, rng: rng(mixed + Math.imul(salt + 1, 0x27d4eb2f)) };
}

/** A Monday as a planner reads it: plain data, small enough to print. */
export function observe(state: GameState) {
  const schedule = weekSchedule(state);
  const lastDay = addDays(state.scenario.today, 6);
  return {
    week: state.week,
    weeksLeft: RUN_WEEKS - state.week,
    today: state.scenario.today,
    phase: state.phase,
    cash: state.cash,
    goodwill: state.goodwill,
    score: worth(state),
    chaos: state.chaos,
    orders: state.orders.map((order) => ({ ...order, new: state.newOrderIds.includes(order.id) })),
    items: state.scenario.items.map((item) => ({
      id: item.id,
      kind: item.replenishment,
      onHand: item.onHand,
      leadTimeDays: item.leadTimeDays,
      bom: item.bom,
      routing: item.routing.map((s) => ({ station: s.processId, hoursEach: s.laborTime, setupHours: s.setupTime })),
      policy: item.policy
    })),
    purchaseOrders: state.scenario.purchaseOrders,
    tickets: currentPlan(state)
      .items.flatMap((item) => item.plannedOrders)
      .map((ticket) => ({
        id: ticket.id,
        type: ticket.type,
        itemId: ticket.itemId,
        quantity: ticket.quantity,
        releaseDate: ticket.releaseDate,
        dueDate: ticket.dueDate,
        dueThisWeek: ticket.releaseDate <= lastDay
      })),
    jobs: schedule.jobs.map((view) => {
      const job = state.scenario.jobs.find((entry) => entry.id === view.jobId);
      return {
        id: view.jobId,
        itemId: job?.itemId,
        quantity: job?.quantity,
        dueDate: job?.dueDate,
        deadlineType: job?.deadlineType,
        priority: job?.priority,
        finishes: view.projectedFinishDay,
        late: view.late
      };
    }),
    crew: CREW.map((person) => ({
      id: person.id,
      home: person.home,
      abilities: [...person.abilities, ...(state.skills?.[person.id] ?? [])],
      week: state.roster[person.id]
    })),
    stations: places(state).map((place) => ({
      id: place,
      overtime: state.overtime[place as keyof typeof state.overtime] ?? null,
      crewByDay: [0, 1, 2, 3, 4].map((day) => crewAt(state, place, day))
    })),
    secondMachine: state.secondMachine ?? null
  };
}

export type Observation = ReturnType<typeof observe>;
