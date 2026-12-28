// SPDX-License-Identifier: AGPL-3.0-only
// Stop the clock: one move made in the middle of a week that is already playing.
// The week is planned again from its Monday with the move in it, and the move is
// kept only when everything before the clock stopped comes out the same.
import { addDays, DAY_MS, dayToMs } from "./dates.ts";
import { advanceWeek, applyMove, isAway } from "./game.ts";
import type { GameState, WeekReport } from "./types.ts";
import { type PersonId, PERSON_NAME, type Place, placeName, STATION_NAME, type StationId } from "./world.ts";

export type MidweekMove =
  /** Moves a person from the day after the clock stopped to Friday. */
  | { type: "assign"; personId: PersonId; stationId: Place | null }
  /** Adds the Saturday shift at a station. */
  | { type: "saturday"; stationId: StationId }
  /** Asks the supplier to deliver a truck sooner, as the planning move does. */
  | { type: "expedite"; poId: string };

export type MidweekResult = { weekStart: GameState; state: GameState; refused?: string };

const PAST_CHANGED = "That would change what has already happened this week.";

/**
 * True when two reports of the same week tell the same story up to `at`: every
 * step that started before then is on the same station at the same time, and
 * every truck, finished job and shipment of an earlier day is the same.
 */
export function samePast(before: WeekReport, after: WeekReport, at: number): boolean {
  const today = addDays(before.startDay, Math.floor((at - dayToMs(before.startDay)) / DAY_MS));
  const started = (report: WeekReport) => report.slots.filter((slot) => slot.start < at);
  const [old, now] = [started(before), started(after)];
  if (old.length !== now.length) return false;
  for (const slot of old) {
    const twin = now.find((other) => other.operationId === slot.operationId);
    if (!twin || twin.jobId !== slot.jobId || twin.stationId !== slot.stationId || twin.start !== slot.start)
      return false;
    // A step still running when the clock stopped may end at another time, but not before the clock.
    if (twin.end !== slot.end && (slot.end <= at || twin.end <= at)) return false;
  }
  const earlier = (report: WeekReport) =>
    JSON.stringify([
      report.received.filter((entry) => entry.day < today),
      report.completed.filter((entry) => entry.day < today),
      report.shipped.filter((entry) => entry.day < today)
    ]);
  return earlier(before) === earlier(after);
}

/**
 * Plays one move at `at` (epoch ms) in the week that was run from `weekStart`.
 * Returns the Monday state with the move in it and the state after the week.
 * A move that cannot be played returns the Monday state unchanged, the week as
 * it was, and says why.
 */
export function stopTheClock(weekStart: GameState, at: number, move: MidweekMove): MidweekResult {
  const played = advanceWeek(weekStart);
  const refuse = (refused: string): MidweekResult => ({ weekStart, state: played, refused });
  if (weekStart.phase !== "planning") return refuse("The run is over.");

  const monday = weekStart.scenario.today;
  /** The day the clock stopped on: 0 is Monday. */
  const day = Math.floor((at - dayToMs(monday)) / DAY_MS);
  if (!Number.isFinite(at) || day < 0 || day > 6) return refuse("The clock can only stop inside this week.");

  let changed = weekStart;
  switch (move.type) {
    case "assign": {
      if (day >= 4) return refuse("The week has no working day left to change.");
      const person = PERSON_NAME[move.personId] ?? "That person";
      // A day the person is away has nobody to move.
      const days = [1, 2, 3, 4].filter((d) => d > day && !isAway(weekStart, move.personId, d));
      if (days.length === 0) return refuse(`${person} is away for the rest of the week.`);
      if (days.every((d) => weekStart.roster[move.personId]?.[d] === move.stationId)) {
        return refuse(
          move.stationId
            ? `${person} is already at the ${placeName(move.stationId)} for the rest of the week.`
            : `${person} is already off the floor for the rest of the week.`
        );
      }
      for (const d of days) {
        const next = applyMove(changed, { type: "assign", personId: move.personId, day: d, stationId: move.stationId });
        if (next.refused) return refuse(next.refused);
        changed = next.state;
      }
      break;
    }
    case "saturday": {
      if (day >= 5) return refuse("Saturday has already begun.");
      const name = STATION_NAME[move.stationId] ?? "That station";
      const shift = weekStart.overtime[move.stationId];
      if (shift === "saturday") return refuse(`The ${name} already works this Saturday.`);
      // A station has one kind of overtime, and the evenings of this week are partly worked.
      if (shift === "evening")
        return refuse(`The ${name} already works evenings this week. A station gets one kind of overtime.`);
      const next = applyMove(changed, { type: "overtime", stationId: move.stationId, shift: "saturday" });
      if (next.refused) return refuse(next.refused);
      changed = next.state;
      break;
    }
    case "expedite": {
      const po = weekStart.scenario.purchaseOrders.find((entry) => entry.id === move.poId);
      if (!po) return refuse("That purchase order is not open.");
      // In planning a second press takes the request back. Mid-week the truck is already coming sooner.
      if (weekStart.expeditedThisWeek[po.id] !== undefined)
        return refuse("The supplier has already brought that truck in sooner once.");
      const today = addDays(monday, day);
      if (po.dueDate <= today) return refuse("That truck has already arrived.");
      const next = applyMove(changed, { type: "expedite", poId: po.id });
      if (next.refused) return refuse(next.refused);
      // No truck can arrive on a day that is already here: the soonest is tomorrow.
      const tomorrow = addDays(today, 1);
      const asked = next.state.scenario.purchaseOrders.find((entry) => entry.id === po.id)?.dueDate ?? po.dueDate;
      const dueDate = asked < tomorrow ? tomorrow : asked;
      if (dueDate >= po.dueDate) return refuse("That order already arrives as soon as it can.");
      changed = {
        ...next.state,
        scenario: {
          ...next.state.scenario,
          purchaseOrders: next.state.scenario.purchaseOrders.map((entry) =>
            entry.id === po.id ? { ...entry, dueDate } : entry
          )
        }
      };
      break;
    }
    default:
      return refuse("That move cannot be made in the middle of a week.");
  }

  const replayed = advanceWeek(changed);
  const before = played.history[played.history.length - 1];
  const after = replayed.history[replayed.history.length - 1];
  if (!before || !after || !samePast(before, after, at)) return refuse(PAST_CHANGED);
  // A person sent elsewhere for the rest of a week is back on the standing crew plan next Monday:
  // the move answers this week's trouble, and does not rewrite the plan for the weeks after.
  return { weekStart: changed, state: move.type === "assign" ? { ...replayed, roster: played.roster } : replayed };
}
