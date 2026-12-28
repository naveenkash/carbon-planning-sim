// SPDX-License-Identifier: AGPL-3.0-only
// The planner's suggestion for a week: a list of moves the player can take as it is.
// It is in two parts. The routine is a fixed set of rules, cheap enough to play whole runs with. The search
// starts from the routine's week and tries one change at a time, keeping a change only when the weeks that
// follow come out better with it. The weeks that follow are played on futures drawn again, never the run's own.
import { addDays } from "./dates.ts";
import { HOLDING_RATE } from "./economy.ts";
import { playMoves, unseen, worth } from "./env.ts";
import { abilitiesOf, advanceWeek, applyMove, currentPlan, isAway, weekSchedule } from "./game.ts";
import type { GameState, Move } from "./types.ts";
import {
  baseOf,
  CREW,
  type PersonId,
  type Place,
  RUN_WEEKS,
  secondOf,
  SELLABLE,
  type StationId,
  STATIONS,
  UNIT_VALUE
} from "./world.ts";

/** The numbers the routine plays by. The gym tunes them; the game ships the best set found. */
export type Knobs = {
  /** Days after MRP's own date that a bike is started: a finished bike is the dearest thing to keep on a shelf. */
  bikeLate: number;
  /** Days before MRP's own date that a frame or box is started, and that a part is ordered. */
  partEarly: number;
  buyEarly: number;
  /** Near the end of the run a ticket is left alone when it is due later than this many days before the last day. */
  trimBike: number;
  trimPart: number;
  trimBuy: number;
  /** Hours of work waiting at the welder or the bench above which a second person goes there. */
  helpWelder: number;
  helpBench: number;
  /** Hours of work waiting above which the station also works evenings. */
  eveningWelder: number;
  eveningBench: number;
};

// Found by `pnpm gym:tune --method grid` on 150 randomized workshops (seeds 1000 to 1149).
export const KNOBS: Knobs = {
  bikeLate: 7,
  partEarly: 7,
  buyEarly: 0,
  trimBike: 0,
  trimPart: 7,
  trimBuy: 14,
  helpWelder: 0,
  helpBench: 80,
  eveningWelder: 75,
  eveningBench: 100
};

/** A ticket by what it is for, which stays the same when the plan is worked out again. */
export const ticketKey = (ticket: { itemId: string; dueDate: string }) => `${ticket.itemId}@${ticket.dueDate}`;

export type Routine = { state: GameState; moves: Move[] };

/** The last day of the run, seen from this Monday. */
const runEnd = (state: GameState) => addDays(state.scenario.today, (RUN_WEEKS - state.week) * 7 - 1);

/** Hours of work the jobs on the floor still need at each station. */
export function hoursWaiting(state: GameState): Record<StationId, number> {
  const hours: Record<StationId, number> = { saw: 0, welder: 0, paint: 0, bench: 0 };
  for (const job of state.scenario.jobs) {
    const item = state.scenario.items.find((entry) => entry.id === job.itemId);
    const total = job.quantity + (Number(job.scrapQuantity) || 0);
    for (const step of item?.routing ?? []) {
      const done = Number(job.quantityComplete?.[step.id]) || 0;
      if (done >= total) continue;
      const station = step.processId as StationId;
      if (!(station in hours)) continue;
      hours[station] += (total - done) * step.laborTime + (done > 0 ? 0 : step.setupTime);
    }
  }
  return hours;
}

/** The week the rules alone would plan. `hold` names tickets to leave alone this week. */
export function routine(start: GameState, knobs: Knobs = KNOBS, hold: readonly string[] = []): Routine {
  let state = start;
  const moves: Move[] = [];
  const play = (move: Move) => {
    const result = applyMove(state, move);
    if (result.refused) return false;
    state = result.state;
    moves.push(move);
    return true;
  };
  if (state.secondMachine) play({ type: "machine", stationId: null });

  const lastDay = addDays(state.scenario.today, 6);
  const end = runEnd(state);
  const kind = new Map(state.scenario.items.map((item) => [item.id, item.replenishment]));
  const rule = (itemId: string) =>
    (SELLABLE as readonly string[]).includes(itemId)
      ? { early: -knobs.bikeLate, trim: knobs.trimBike }
      : kind.get(itemId) === "Make"
        ? { early: knobs.partEarly, trim: knobs.trimPart }
        : { early: knobs.buyEarly, trim: knobs.trimBuy };
  for (let guard = 0; guard < 80; guard++) {
    const ticket = currentPlan(state)
      .items.flatMap((item) => item.plannedOrders)
      .find((planned) => {
        const { early, trim } = rule(planned.itemId);
        return (
          planned.releaseDate <= addDays(lastDay, Math.round(early)) &&
          planned.dueDate <= addDays(end, -Math.round(trim)) &&
          !hold.includes(ticketKey(planned))
        );
      });
    if (!ticket || !play({ type: "release", plannedOrderId: ticket.id })) break;
  }

  // The crew plan stays from week to week, so the routine sets it each Monday. A machine-paced station needs one
  // person only while it has work: its person does that first, then helps where hands shorten the work.
  const waiting = hoursWaiting(state);
  const daysOf = (stationId: StationId) => Math.min(5, Math.ceil(waiting[stationId] / 8));
  const helper = (personId: PersonId, home: StationId, to: StationId, wanted: boolean) => {
    const from = wanted ? daysOf(home) : 5;
    const week = [0, 1, 2, 3, 4].map((day) => (day < from ? home : to));
    const now = state.roster[personId] ?? [];
    if (week.every((place, day) => now[day] === place)) return;
    if (week.every((place) => place === week[0])) {
      play({ type: "assign", personId, day: "week", stationId: week[0]! });
      return;
    }
    week.forEach((place, day) => {
      if (now[day] !== place && !isAway(state, personId, day))
        play({ type: "assign", personId, day, stationId: place });
    });
  };
  helper("chen", "paint", "welder", waiting.welder > knobs.helpWelder);
  helper("asha", "saw", "bench", waiting.bench > knobs.helpBench);
  for (const person of CREW) {
    if (person.id === "chen" || person.id === "asha") continue;
    if ((state.roster[person.id] ?? []).some((place) => place !== person.home)) {
      play({ type: "assign", personId: person.id, day: "week", stationId: person.home });
    }
  }
  if (waiting.welder > knobs.eveningWelder) play({ type: "overtime", stationId: "welder", shift: "evening" });
  if (waiting.bench > knobs.eveningBench) play({ type: "overtime", stationId: "bench", shift: "evening" });
  return { state, moves };
}

export type SearchOptions = {
  knobs?: Knobs;
  /** Weeks played ahead to judge a change, this one included. */
  horizon?: number;
  /** Futures each change is judged on. */
  samples?: number;
  /** A change is kept only when it is worth at least this much. */
  threshold?: number;
  /** Stops the search after this many weeks-ahead plays, for a screen that cannot wait. */
  budget?: number;
  /** Asked before each weeks-ahead play; true stops the search with what it has kept so far. */
  stop?: () => boolean;
};

/** The search as the game runs it: a suggestion in a few seconds. */
export const IN_GAME: SearchOptions = { horizon: 3, samples: 1, threshold: 80 };

/** One change the search may make to the routine's week. */
export type Change = { name: string; hold?: string; moves?: Move[] };

type Plan = { hold: string[]; extra: Move[] };

/** What stock on the shelf is still worth when the weeks played ahead stop before the run does. */
const SHELF_VALUE = 0.9;

function terminal(state: GameState): number {
  if (state.phase === "over") return worth(state);
  let stock = 0;
  for (const item of state.scenario.items) stock += item.onHand * (UNIT_VALUE[item.id] ?? 0);
  return worth(state) + stock * (SHELF_VALUE - HOLDING_RATE);
}

/** Every single change worth trying on the week the routine planned. */
export function changes(monday: GameState, planned: Routine): Change[] {
  const state = planned.state;
  const list: Change[] = [];
  const today = state.scenario.today;
  const lastDay = addDays(today, 6);

  for (const id of state.newOrderIds) list.push({ name: `decline ${id}`, moves: [{ type: "decline", orderId: id }] });

  const before = new Set(currentPlan(monday).items.flatMap((item) => item.plannedOrders.map(ticketKey)));
  const left = currentPlan(state).items.flatMap((item) => item.plannedOrders);
  const leftKeys = new Set(left.map(ticketKey));
  // A ticket the routine started is one it had on Monday and has no longer.
  for (const key of before) if (!leftKeys.has(key)) list.push({ name: `hold ${key}`, hold: key });
  for (const ticket of left) {
    if (ticket.releaseDate <= addDays(lastDay, 7)) {
      list.push({ name: `early ${ticketKey(ticket)}`, moves: [{ type: "release", plannedOrderId: ticket.id }] });
    }
  }

  const schedule = weekSchedule(state);
  const weekEnd = schedule.now + 7 * 86_400_000;
  const busy = new Set(
    schedule.operations
      .filter((operation) => operation.workCenterId && (operation.start ?? weekEnd) < weekEnd)
      .map((operation) => baseOf(operation.workCenterId!))
  );
  for (const stationId of STATIONS) {
    if (!busy.has(stationId)) continue;
    list.push({ name: `saturday ${stationId}`, moves: [{ type: "overtime", stationId, shift: "saturday" }] });
    list.push({ name: `evening ${stationId}`, moves: [{ type: "overtime", stationId, shift: "evening" }] });
  }

  for (const person of CREW) {
    const can = abilitiesOf(state, person.id).filter((stationId) => stationId !== person.home);
    for (const stationId of can) {
      // The whole week, or from a day on: the first days at home clear the home station's own work.
      for (const from of [0, 1, 2, 3, 4]) {
        const days = [0, 1, 2, 3, 4].filter((day) => day >= from && !isAway(state, person.id, day));
        if (days.length === 0) continue;
        list.push({
          name: `${person.id} to ${stationId} from day ${from}`,
          moves:
            from === 0
              ? [{ type: "assign", personId: person.id, day: "week", stationId }]
              : days.map((day) => ({ type: "assign" as const, personId: person.id, day, stationId }))
        });
      }
    }
    for (const stationId of abilitiesOf(state, person.id)) {
      list.push({
        name: `second ${stationId} with ${person.id}`,
        moves: [
          { type: "machine", stationId },
          { type: "assign", personId: person.id, day: "week", stationId: secondOf(stationId) }
        ]
      });
    }
  }

  for (const job of schedule.jobs) {
    if (!job.late) continue;
    const entry = state.scenario.jobs.find((other) => other.id === job.jobId);
    if (!entry) continue;
    if (entry.deadlineType !== "ASAP")
      list.push({ name: `rush ${job.jobId}`, moves: [{ type: "rush", jobId: job.jobId }] });
    if (entry.priority !== 1) {
      list.push({ name: `first ${job.jobId}`, moves: [{ type: "priority", jobId: job.jobId, priority: 1 }] });
    }
  }

  for (const po of state.scenario.purchaseOrders) {
    if (state.expeditedEver.includes(po.id) || po.dueDate <= addDays(today, 1)) continue;
    if (po.dueDate <= addDays(today, 14))
      list.push({ name: `expedite ${po.id}`, moves: [{ type: "expedite", poId: po.id }] });
  }
  return list;
}

export type Advice = {
  /** The moves to play on the Monday the advice was asked for, in order. */
  moves: Move[];
  /** The Monday with the moves played. */
  state: GameState;
  /** The changes the search kept on top of the routine, and what each was judged to be worth. */
  kept: { name: string; gain: number }[];
  /** Weeks-ahead plays the search made. */
  tried: number;
};

/**
 * The suggested week. With `horizon` 0 it is the routine alone.
 */
export function advise(monday: GameState, options: SearchOptions = {}): Advice {
  const knobs = options.knobs ?? KNOBS;
  const horizon = options.horizon ?? RUN_WEEKS;
  const samples = options.samples ?? 2;
  const threshold = options.threshold ?? 40;
  const budget = options.budget ?? Number.POSITIVE_INFINITY;
  let tried = 0;
  const spent = () => tried >= budget || (options.stop?.() ?? false);

  const build = (plan: Plan) => {
    const planned = routine(monday, knobs, plan.hold);
    const played = playMoves(planned.state, plan.extra);
    const refusedMoves = new Set(played.refused.map((entry) => entry.move));
    return { state: played.state, moves: [...planned.moves, ...plan.extra.filter((move) => !refusedMoves.has(move))] };
  };
  const value = (state: GameState): number => {
    let sum = 0;
    for (let sample = 0; sample < samples; sample++) {
      tried++;
      let at = advanceWeek(unseen(state, sample));
      for (let week = 1; week < horizon && at.phase === "planning"; week++) at = advanceWeek(routine(at, knobs).state);
      sum += terminal(at);
    }
    return sum / samples;
  };
  const withChange = (plan: Plan, change: Change): Plan => ({
    hold: change.hold ? [...plan.hold, change.hold] : plan.hold,
    extra: change.moves ? [...plan.extra, ...change.moves] : plan.extra
  });

  let plan: Plan = { hold: [], extra: [] };
  let best = build(plan);
  const kept: Advice["kept"] = [];
  if (horizon <= 0 || monday.phase !== "planning") return { ...best, kept, tried };

  let bestValue = value(best.state);
  const scored: { change: Change; gain: number }[] = [];
  for (const change of changes(monday, routine(monday, knobs))) {
    if (spent()) break;
    scored.push({ change, gain: value(build(withChange(plan, change)).state) - bestValue });
  }
  scored.sort((a, b) => b.gain - a.gain);
  let first = true;
  for (const { change, gain } of scored) {
    if (gain < threshold || spent()) break;
    const next = withChange(plan, change);
    const built = build(next);
    // The first is already judged against the routine; each one after it is judged again with what was kept.
    const nextValue = first ? bestValue + gain : value(built.state);
    first = false;
    if (nextValue - bestValue < threshold) continue;
    kept.push({ name: change.name, gain: Math.round(nextValue - bestValue) });
    plan = next;
    best = built;
    bestValue = nextValue;
  }
  return { ...best, kept, tried };
}

/** People who may be assigned, for callers that list them. */
export type { PersonId, Place };
