// SPDX-License-Identifier: AGPL-3.0-only
// What one move changed, in words. It reads Carbon's plan and schedule before
// and after the move and reports the difference; it decides nothing itself.
import type { DeadlineType, ReorderingPolicy, ScenarioPolicy } from "@engine";
import { addDays, DAY_MS, dayLabel, daysBetween, HOUR_MS, timeLabel } from "./dates.ts";
import { CALL_BONUS } from "./economy.ts";
import { crewAt, currentPlan, places, plannedCharges, staffedHours, weekSchedule } from "./game.ts";
import type { GameState, Move } from "./types.ts";
import { count, duration } from "./words.ts";
import {
  baseOf,
  MACHINE_PACED,
  PERSON_NAME,
  type Place,
  placeName,
  SELLABLE,
  secondOf,
  STATION_NAME,
  UNIT_VALUE
} from "./world.ts";

export type Tone = "good" | "bad" | "plain";
export type Effect = {
  /** What was measured, in plain words: "Due date", "Place in line". */
  label: string;
  /** The value after the move. */
  text: string;
  tone: Tone;
  /** The value before the move, when the move changed one. */
  was?: string;
};
export type Explanation = {
  /** One word for what was done: "Started", "Rushed". */
  verb: string;
  title: string;
  /** The planning rule behind the move, in one sentence. */
  lesson: string;
  /** Why the game offered this move at all: for a released ticket, the demand MRP saw. */
  because?: string;
  effects: Effect[];
  /** The station or floor spot the move lands on, if any. */
  where: string | null;
  /** Ids of the jobs, orders and purchase orders the move changed. */
  touched: string[];
};

const money = (value: number) => `${value < 0 ? "−" : ""}$${Math.abs(Math.round(value)).toLocaleString("en-US")}`;
const nth = (n: number) => `${n}${n % 100 >= 11 && n % 100 <= 13 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th")}`;
const days = (n: number) => `${Math.abs(n)} ${Math.abs(n) === 1 ? "day" : "days"}`;

type Read = {
  suggestions: number;
  fees: number;
  jobs: Map<
    string,
    {
      place: number;
      day: string | null;
      late: boolean;
      station: string | null;
      /** When its first step starts and its last one ends, if the schedule has room for it. */
      start: number | null;
      end: number | null;
    }
  >;
  hours: Record<string, number>;
  /** Each step a station works on: the hours on the clock it takes while somebody is there. */
  steps: Map<string, { jobId: string; name: string; station: string; hours: number; people: number }>;
};

function read(state: GameState): Read {
  const schedule = weekSchedule(state);
  const end = schedule.now + 7 * DAY_MS;
  const jobs: Read["jobs"] = new Map();
  schedule.jobs.forEach((job, index) => {
    const timed = schedule.operations
      .filter((op) => op.jobId === job.jobId && op.start !== null && op.workCenterId)
      .sort((a, b) => (a.start ?? 0) - (b.start ?? 0));
    const first = timed[0];
    const ends = timed.flatMap((op) => (op.end === null ? [] : [op.end]));
    jobs.set(job.jobId, {
      place: index + 1,
      day: job.projectedFinishDay,
      late: job.late,
      station: first?.workCenterId ?? null,
      start: first?.start ?? null,
      end: ends.length > 0 ? Math.max(...ends) : null
    });
  });
  const hours: Record<string, number> = {};
  const staffed = staffedHours(state, schedule);
  const steps: Read["steps"] = new Map();
  for (const op of schedule.operations) {
    if (op.start === null || op.end === null || !op.workCenterId) continue;
    const worked = (staffed[op.workCenterId] ?? []).reduce(
      (sum, open) => sum + Math.max(0, Math.min(open.end, op.end!) - Math.max(open.start, op.start!)),
      0
    );
    steps.set(op.id, {
      jobId: op.jobId,
      name: op.name,
      station: op.workCenterId,
      hours: worked / HOUR_MS,
      people: op.operators.length
    });
  }
  for (const [stationId, windows] of Object.entries(staffed)) {
    hours[stationId] = windows.reduce(
      (sum, open) => sum + Math.max(0, Math.min(open.end, end) - Math.max(open.start, schedule.now)) / HOUR_MS,
      0
    );
  }
  return {
    // Only the tickets to do this week, the same count the Tickets page shows.
    suggestions: currentPlan(state).items.reduce(
      (sum, item) =>
        sum + item.plannedOrders.filter((order) => order.releaseDate <= addDays(state.scenario.today, 6)).length,
      0
    ),
    fees: plannedCharges(state).reduce((sum, charge) => sum + charge.amount, 0),
    jobs,
    hours,
    steps
  };
}

/** Carbon's reorder policies in plain words. Carbon's own name follows in the lesson. */
export const REORDER_NAME: Record<ReorderingPolicy, string> = {
  "Demand-Based Reorder": "Order what is needed",
  "Fixed Reorder Quantity": "Order a fixed amount",
  "Maximum Quantity": "Fill up to a maximum",
  "Manual Reorder": "No tickets"
};
const REORDER_LESSON: Record<ReorderingPolicy, string> = {
  "Demand-Based Reorder":
    "Carbon calls this Demand-Based Reorder. It orders what orders, jobs and the forecast ask for, in time for the day they need it. Spare stock is extra on top, kept for a late truck.",
  "Fixed Reorder Quantity":
    "Carbon calls this Fixed Reorder Quantity. When the shelf will fall below the level, it orders the same amount every time.",
  "Maximum Quantity":
    "Carbon calls this Maximum Quantity. When the shelf will fall below the level, it orders enough to fill the shelf back to the maximum. Fewer, bigger orders, and more on the shelf.",
  "Manual Reorder":
    "Carbon calls this Manual Reorder. It writes no ticket for the item and only shows the week it runs short. Ordering is up to you."
};
/** An item's reorder rule in one line, with its numbers. */
export function reorderSummary(policy: ScenarioPolicy): string {
  switch (policy.reorderingPolicy) {
    case "Demand-Based Reorder":
      return policy.demandAccumulationSafetyStock > 0
        ? `order what is needed, and keep ${policy.demandAccumulationSafetyStock} spare`
        : "order what is needed";
    case "Fixed Reorder Quantity":
      return `below ${policy.reorderPoint}, order ${policy.reorderQuantity}`;
    case "Maximum Quantity":
      return `below ${policy.reorderPoint}, fill up to ${policy.maximumInventoryQuantity}`;
    default:
      return "no tickets";
  }
}

/** Carbon's deadline types as the game writes them. */
export const DEADLINE_NAME: Record<DeadlineType, string> = {
  ASAP: "ASAP",
  "Hard Deadline": "Hard deadline",
  "Soft Deadline": "Soft deadline",
  "No Deadline": "No deadline"
};
/** What each deadline type tells the scheduler, in one sentence. */
export const DEADLINE_MEANS: Record<DeadlineType, string> = {
  ASAP: "ASAP goes ahead of every job with a date.",
  "Hard Deadline": "A hard deadline is a date that must be kept.",
  "Soft Deadline": "A soft deadline is a date to aim for, so every hard deadline goes before it.",
  "No Deadline": "A job with no deadline goes last and is never counted late."
};

const WEEKDAY = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];

/** The customer's order a job of finished goods is made for: the first one promised in the week after the job's date. */
export function orderFedBy(state: GameState, job: { itemId: string; dueDate?: string | null }) {
  const due = job.dueDate;
  if (!due) return undefined;
  // Carbon plans in whole weeks, so a job is due the Sunday before the week it is needed in.
  const next = addDays(due, 7);
  return state.orders
    .filter((card) => card.itemId === job.itemId && card.promisedDate > due && card.promisedDate <= next)
    .sort((a, b) => a.promisedDate.localeCompare(b.promisedDate))[0];
}

/**
 * What to say of a job that finishes after its own date. That date is the Sunday before the order's week, so a
 * job started for an order that came late misses it and still ships on time: the player is told which.
 */
function lateFor(state: GameState, job: { itemId: string; dueDate?: string | null }, ready: string): Effect {
  const order = orderFedBy(state, job);
  // A part has no customer waiting on that Sunday, so its date is only stated: the finish time beside it tells the rest.
  if (!order) return { label: "Due date", text: dayLabel(job.dueDate!), tone: "plain" };
  const spare = daysBetween(ready, order.promisedDate);
  return spare >= 0
    ? {
        label: "Ready",
        text:
          spare === 0
            ? `${dayLabel(ready)}, the day the order ships`
            : `${dayLabel(ready)}, ${days(spare)} before the order ships`,
        tone: "good"
      }
    : {
        label: "Ready",
        text: `${dayLabel(ready)}, ${days(spare)} after the order should ship`,
        tone: "bad"
      };
}

/**
 * Says what `move` changed between two states. A job just started shows when it starts and finishes; the day
 * any other job finishes is given only as sooner or later, never as a date: calling that day is the player's job.
 */
export function explainMove(before: GameState, after: GameState, move: Move): Explanation {
  const was = read(before);
  const now = read(after);
  const itemName = (id: string) => after.scenario.items.find((item) => item.id === id)?.name ?? id;
  const effects: Effect[] = [];

  /** How the move shifted every job that was already on the floor. */
  const ripple = (skip: string | null) => {
    const moved: Effect[] = [];
    for (const [jobId, job] of now.jobs) {
      const old = was.jobs.get(jobId);
      if (!old || jobId === skip || !old.day || !job.day) continue;
      const shift = daysBetween(old.day, job.day);
      if (shift === 0 && old.late === job.late) continue;
      const lateness =
        job.late === old.late ? (job.late ? ", still late" : "") : job.late ? ", now late" : ", now on time";
      moved.push({
        label: jobId,
        text: `${shift === 0 ? "Finishes the same day" : `Finishes ${days(shift)} ${shift > 0 ? "later" : "sooner"}`}${lateness}`,
        tone: shift > 0 || (job.late && !old.late) ? "bad" : "good"
      });
    }
    effects.push(...moved.slice(0, 4));
    if (moved.length > 4) effects.push({ label: "Other jobs", text: `${moved.length - 4} more moved`, tone: "plain" });
    return moved.length;
  };
  const tail = () => {
    if (now.suggestions !== was.suggestions) {
      effects.push({
        label: "Tickets left this week",
        text: `${now.suggestions} ${now.suggestions === 1 ? "ticket" : "tickets"}`,
        was: `${was.suggestions}`,
        tone: "plain"
      });
    }
    if (now.fees !== was.fees) {
      effects.push({
        label: "Extra costs this week",
        text: money(now.fees),
        was: money(was.fees),
        tone: now.fees < was.fees ? "bad" : "good"
      });
    }
  };

  /** Where a job now stands in line and whether it finishes sooner, against before the move. */
  const inLine = (jobId: string) => {
    const old = was.jobs.get(jobId);
    const placed = now.jobs.get(jobId);
    if (old && placed) {
      effects.push({
        label: "Place in line",
        text: `${nth(placed.place)} of ${now.jobs.size} jobs`,
        was: nth(old.place),
        tone: placed.place < old.place ? "good" : "plain"
      });
      if (old.day && placed.day) {
        const shift = daysBetween(old.day, placed.day);
        effects.push({
          label: jobId,
          text: shift === 0 ? "Finishes the same day" : `Finishes ${days(shift)} ${shift > 0 ? "later" : "sooner"}`,
          tone: shift < 0 ? "good" : shift > 0 ? "bad" : "plain"
        });
      }
    }
    return placed;
  };

  switch (move.type) {
    case "release": {
      const order = currentPlan(before)
        .items.flatMap((item) => item.plannedOrders)
        .find((planned) => planned.id === move.plannedOrderId);
      const planned = currentPlan(before).items.find((item) =>
        item.plannedOrders.some((entry) => entry.id === move.plannedOrderId)
      );
      // On a ticket "then" is the date printed above it; here the date has to be said.
      const stocked = before.scenario.items.find((item) => item.id === order?.itemId);
      const because =
        planned && order
          ? whyOrdered(
              planned,
              order,
              stocked && { onHand: stocked.onHand, made: stocked.replenishment === "Make" }
            ).replace(/^By then/, `By ${dayLabel(order.dueDate)}`)
          : undefined;
      const job = after.scenario.jobs.find((j) => !before.scenario.jobs.some((old) => old.id === j.id));
      if (job) {
        const placed = now.jobs.get(job.id);
        if (placed && job.dueDate) {
          effects.push(
            placed.day === null
              ? { label: "Due date", text: "No station has time for it this week", tone: "bad" }
              : placed.late
                ? lateFor(after, job, placed.day)
                : { label: "Due date", text: `On time for ${dayLabel(job.dueDate)}`, tone: "good" }
          );
        }
        // The same clock the week shows as it plays: when the first step starts and the last one ends.
        if (placed && placed.start !== null && placed.end !== null) {
          effects.push({ label: "Starts", text: timeLabel(placed.start), tone: "plain" });
          effects.push({ label: "Finishes", text: timeLabel(placed.end), tone: "plain" });
        }
        effects.push({
          label: "Place in line",
          text: placed
            ? `${nth(placed.place)} of ${now.jobs.size} ${now.jobs.size === 1 ? "job" : "jobs"} on the floor`
            : "Joins the line",
          tone: "plain"
        });
        if (placed?.station) {
          effects.push({ label: "First station", text: placeName(placed.station), tone: "plain" });
        }
        ripple(job.id);
        tail();
        return {
          verb: "Started",
          title: `Make ${count(job.quantity, itemName(job.itemId))}`,
          lesson:
            "A ticket is only a suggestion. Started, it is a real job: it waits its turn at each station, and the job due first goes first.",
          because,
          effects,
          where: placed?.station ?? "stock",
          touched: [job.id]
        };
      }
      const po = after.scenario.purchaseOrders.find(
        (p) => !before.scenario.purchaseOrders.some((old) => old.id === p.id)
      );
      if (po) {
        const wanted = order?.dueDate ?? po.dueDate;
        const slip = daysBetween(wanted, po.dueDate);
        effects.push(
          slip > 0
            ? { label: "Arrives", text: `${dayLabel(po.dueDate)}, ${days(slip)} after it is needed`, tone: "bad" }
            : { label: "Arrives", text: `${dayLabel(po.dueDate)}, in time`, tone: "good" }
        );
        effects.push({
          label: "Cost",
          text: `${money(-po.quantity * (UNIT_VALUE[po.itemId] ?? 0))} when the truck lands`,
          tone: "plain"
        });
        tail();
        return {
          verb: "Ordered",
          title: `Buy ${count(po.quantity, itemName(po.itemId))}`,
          lesson:
            slip > 0
              ? "A supplier needs time to deliver. Ordered this late, the part arrives after the job that needs it. Pay to bring the truck in sooner, or the part is flown in at 3 times the price."
              : "Ordering parts puts a truck on the way. The planner counts them as stock from the day the truck lands.",
          because,
          effects,
          where: "dock",
          touched: [po.id]
        };
      }
      break;
    }
    case "deadline":
    case "priority": {
      const job = after.scenario.jobs.find((entry) => entry.id === move.jobId);
      const old = before.scenario.jobs.find((entry) => entry.id === move.jobId);
      const placed = inLine(move.jobId);
      const moved = ripple(move.jobId);
      if (moved === 0) effects.push({ label: "Other jobs", text: "None moved", tone: "plain" });
      tail();
      const stayed = placed && was.jobs.get(move.jobId)?.place === placed.place;
      if (move.type === "priority") {
        effects.unshift({ label: "Priority", text: `${move.priority}`, was: `${old?.priority ?? ""}`, tone: "plain" });
        return {
          verb: "Priority",
          title: `${move.jobId} has priority ${move.priority}`,
          lesson: stayed
            ? "Priority did not move it. Carbon looks at priority only between jobs with the same deadline type and the same due date; the lower number goes first."
            : "The lower priority number goes first, between jobs with the same deadline type and the same due date.",
          effects,
          where: placed?.station ?? null,
          touched: [move.jobId]
        };
      }
      effects.unshift({
        label: "Deadline type",
        text: DEADLINE_NAME[move.deadlineType],
        was: old ? DEADLINE_NAME[old.deadlineType] : undefined,
        tone: "plain"
      });
      return {
        verb: "Deadline",
        title: `${move.jobId} ${{ ASAP: "is now ASAP", "Hard Deadline": "now has a hard deadline", "Soft Deadline": "now has a soft deadline", "No Deadline": "now has no deadline" }[move.deadlineType]}`,
        lesson: `Carbon lines jobs up by deadline type first: ASAP, then hard deadline, then soft deadline, then no deadline. ${DEADLINE_MEANS[move.deadlineType]}${job?.dueDate && move.deadlineType !== "ASAP" ? " The due date decides only between jobs of the same type." : ""}`,
        effects,
        where: placed?.station ?? null,
        touched: [move.jobId]
      };
    }
    case "rush": {
      const on = after.rushedThisWeek.includes(move.jobId);
      const placed = inLine(move.jobId);
      const moved = ripple(move.jobId);
      if (on && moved === 0) effects.push({ label: "Other jobs", text: "None moved", tone: "plain" });
      tail();
      return {
        verb: on ? "Rushed" : "Rush undone",
        title: `${move.jobId} ${on ? "goes first" : "back in its normal place"}`,
        lesson: "An ASAP job goes first at every station. Each job it passes waits longer.",
        effects,
        where: placed?.station ?? null,
        touched: [move.jobId]
      };
    }
    case "expedite": {
      const old = before.scenario.purchaseOrders.find((p) => p.id === move.poId);
      const po = after.scenario.purchaseOrders.find((p) => p.id === move.poId);
      if (old && po) {
        const on = after.expeditedThisWeek[po.id] !== undefined;
        effects.push({
          label: "Arrives",
          text: dayLabel(po.dueDate),
          was: dayLabel(old.dueDate),
          tone: po.dueDate < old.dueDate ? "good" : "plain"
        });
        tail();
        return {
          verb: on ? "Sooner delivery" : "Truck put back",
          title: `${po.id}: ${count(po.quantity, itemName(po.itemId))}`,
          lesson:
            "Bringing a truck in sooner costs a fee, and a supplier does it once. It is cheaper than flying parts in for a job that would run without them.",
          effects,
          where: "dock",
          touched: [po.id]
        };
      }
      break;
    }
    case "overtime": {
      const name = STATION_NAME[move.stationId];
      const from = Math.round(was.hours[move.stationId] ?? 0);
      const to = Math.round(now.hours[move.stationId] ?? 0);
      effects.push({
        label: "Open hours",
        text: `${to} this week`,
        was: `${from}`,
        tone: to > from ? "good" : "plain"
      });
      const moved = ripple(null);
      if (move.shift && moved === 0) {
        effects.push({ label: "Jobs", text: "None finishes a day sooner", tone: "bad" });
      }
      tail();
      return {
        verb: move.shift ? "Overtime" : "Extra hours removed",
        title: move.shift
          ? `${name}: ${move.shift === "saturday" ? "Saturday" : "evening"} shift`
          : `${name}: normal hours`,
        lesson: "Extra hours help only at the station where jobs are waiting. At any other station they buy nothing.",
        effects,
        where: move.stationId,
        touched: []
      };
    }
    case "assign": {
      const person = PERSON_NAME[move.personId] ?? move.personId;
      const movedDays = move.day === "week" ? [0, 1, 2, 3, 4] : [move.day];
      const when = move.day === "week" ? "all week" : `on ${WEEKDAY[move.day] ?? "that day"}`;
      const everywhere = [...new Set([...places(before), ...places(after)])];
      const left = everywhere.filter((id) =>
        movedDays.some((day) => before.roster[move.personId]?.[day] === id && id !== move.stationId)
      );
      for (const id of everywhere) {
        const from = Math.round(was.hours[id] ?? 0);
        const to = Math.round(now.hours[id] ?? 0);
        const crew = Math.max(...movedDays.map((day) => crewAt(after, id, day).length));
        if (from !== to) {
          effects.push({
            label: placeName(id),
            text: to === 0 ? "Nobody there. It makes nothing this week" : `${to} hours with someone at it`,
            was: `${from}`,
            tone: to > from ? "good" : "bad"
          });
        } else if (id === move.stationId && crew > 1) {
          effects.push({ label: placeName(id), text: `${crew} people ${when}`, tone: "good" });
        }
      }
      // What working together did to each step: the same work, in fewer hours on the clock.
      const shared = [...now.steps]
        .map(([id, step]) => ({ step, old: was.steps.get(id) }))
        .filter(
          ({ step, old }) =>
            old &&
            old.station === step.station &&
            step.people !== old.people &&
            Math.abs(step.hours - old.hours) >= 0.25
        );
      for (const { step, old } of shared.slice(0, 3)) {
        const job = after.scenario.jobs.find((entry) => entry.id === step.jobId);
        effects.push({
          label: `${step.name} ${job ? count(job.quantity, itemName(job.itemId)) : step.jobId}`,
          text: `${duration(step.hours)} with ${step.people} ${step.people === 1 ? "person" : "people"}`,
          was: duration(old!.hours),
          tone: step.hours < old!.hours ? "good" : "bad"
        });
      }
      /** The stations the move left with nobody, on at least one of its days. */
      const emptied = left.filter((id) => movedDays.some((day) => crewAt(after, id, day).length === 0));
      const together =
        move.stationId !== null && movedDays.some((day) => crewAt(after, move.stationId!, day).length > 1);
      // Where the machine's own cycle is as long as the hands-on work, more hands change nothing.
      const paced = move.stationId !== null && MACHINE_PACED.includes(baseOf(move.stationId));
      if (together && shared.length === 0 && move.stationId) {
        effects.push(
          paced
            ? { label: "Speed", text: "The same. The machine sets the pace here", tone: "plain" }
            : { label: "Work to share", text: `No job needs the ${placeName(move.stationId)} then`, tone: "plain" }
        );
      }
      const moved = ripple(null);
      if (moved === 0) effects.push({ label: "Jobs", text: "None finishes on a different day", tone: "plain" });
      tail();
      return {
        verb: "Crew",
        title: move.stationId
          ? `${person} works the ${placeName(move.stationId)} ${when}`
          : `${person} is off the floor ${when}`,
        lesson:
          together && paced
            ? `At the ${STATION_NAME[baseOf(move.stationId!)]} the machine sets the pace, so a second person does not make a job faster. A second machine would: it runs another job at the same time.`
            : together
              ? "Two people at one station work the same job together, so it ends sooner. Setup is not shared, and the station still runs one job at a time."
              : emptied.length > 0 && move.stationId
                ? `The ${placeName(emptied[0]!)} they left stands still: a station makes nothing on a day with nobody at it. Move people to the station where jobs are waiting.`
                : left.length > 0 && move.stationId
                  ? `The ${placeName(left[0]!)} still has someone at it, so it keeps working. Move people to the station where jobs are waiting.`
                  : "A station with nobody at it makes nothing, however long it is open. Carbon gives work only to a station with a trained person at it.",
        effects,
        where: move.stationId ?? left[0] ?? "stock",
        touched: []
      };
    }
    case "train": {
      const person = PERSON_NAME[move.personId] ?? move.personId;
      effects.push({ label: "Ready", text: "Next week", tone: "plain" });
      tail();
      return {
        verb: "Training",
        title: `${person} is learning the ${STATION_NAME[move.stationId] ?? move.stationId}`,
        lesson:
          "A person trained on more stations can go where the work is waiting. Carbon records this as the abilities an employee has.",
        effects,
        where: move.stationId,
        touched: []
      };
    }
    case "machine": {
      const on = move.stationId;
      const gone = before.secondMachine ?? null;
      const name = on ? STATION_NAME[on] : gone ? STATION_NAME[gone] : "";
      if (on) {
        const staffed = [0, 1, 2, 3, 4].some((day) => crewAt(after, secondOf(on), day).length > 0);
        effects.push({
          label: `${name} 2`,
          text: staffed ? "Ready to work" : "Nobody at it yet. It makes nothing",
          tone: staffed ? "good" : "bad"
        });
      }
      const moved = ripple(null);
      if (moved === 0) effects.push({ label: "Jobs", text: "None finishes on a different day", tone: "plain" });
      tail();
      return {
        verb: on ? "Machine" : "Machine sent back",
        title: on ? `A second ${name} is on the floor` : `The second ${name} went back`,
        lesson: on
          ? "A second machine lets two jobs run at the same time, but only with a trained person at each. In Carbon it is a second work center on the same process, and each job goes to the one that finishes it first."
          : "One machine runs one job at a time. The others wait in line.",
        effects,
        where: on ? secondOf(on) : gone,
        touched: []
      };
    }
    case "policy": {
      const item = after.scenario.items.find((entry) => entry.id === move.itemId);
      const old = before.scenario.items.find((entry) => entry.id === move.itemId);
      const name = item?.name ?? move.itemId;
      const tickets = (state: GameState) => {
        const orders = currentPlan(state).items.find((entry) => entry.itemId === move.itemId)?.plannedOrders ?? [];
        return {
          count: orders.length,
          units: orders.reduce((sum, order) => sum + order.quantity, 0),
          first: orders.map((order) => order.releaseDate).sort()[0] ?? null
        };
      };
      const [then, next] = [tickets(before), tickets(after)];
      const say = (t: typeof then) =>
        t.count === 0 ? "None" : `${t.count} ${t.count === 1 ? "ticket" : "tickets"}, ${t.units} in all`;
      if (item && old && item.policy.reorderingPolicy !== old.policy.reorderingPolicy) {
        effects.push({
          label: "Reorder rule",
          text: REORDER_NAME[item.policy.reorderingPolicy],
          was: REORDER_NAME[old.policy.reorderingPolicy],
          tone: "plain"
        });
      }
      effects.push({
        label: `Tickets for ${name}`,
        text: say(next),
        was: say(then) === say(next) ? undefined : say(then),
        tone: "plain"
      });
      const due = (t: typeof then, state: GameState) =>
        t.first === null ? null : t.first <= state.scenario.today ? "now" : t.first;
      if (next.first && due(next, after) !== due(then, before)) {
        effects.push({
          label: "First ticket",
          text: next.first <= after.scenario.today ? "Do it now" : `Do it by ${dayLabel(next.first)}`,
          was: then.first ? (then.first <= before.scenario.today ? "now" : dayLabel(then.first)) : undefined,
          tone: "plain"
        });
      }
      tail();
      const policy = item?.policy;
      return {
        verb: "Reorder rule",
        title: `${name}: ${policy ? reorderSummary(policy) : ""}`,
        lesson: policy ? REORDER_LESSON[policy.reorderingPolicy] : "",
        effects,
        where: "stock",
        touched: [move.itemId]
      };
    }
    case "decline": {
      const card = before.orders.find((order) => order.id === move.orderId);
      effects.push({ label: "Goodwill", text: `${after.goodwill}`, was: `${before.goodwill}`, tone: "bad" });
      if (card) effects.push({ label: "Sales given up", text: `${money(card.payout)} of sales`, tone: "bad" });
      ripple(null);
      tail();
      return {
        verb: "Declined",
        title: card ? `${card.customer}: ${count(card.quantity, itemName(card.itemId))}` : move.orderId,
        lesson:
          "An order you cannot ship on time costs more late than it costs to turn down. The planner drops it from the tickets.",
        effects,
        where: "ship",
        touched: [move.orderId]
      };
    }
    case "call": {
      effects.push({ label: "If you are right", text: `+${money(CALL_BONUS)}`, tone: "good" });
      effects.push({ label: "If one day off", text: `+${money(CALL_BONUS / 2)}`, tone: "plain" });
      return {
        verb: move.day ? "Guessed" : "Guess removed",
        title: move.day ? `${move.jobId} finishes ${dayLabel(move.day)}` : `${move.jobId}: no guess`,
        lesson: "A job finishes when its last station is done with it, and it waits its turn at each one.",
        effects,
        where: now.jobs.get(move.jobId)?.station ?? null,
        touched: [move.jobId]
      };
    }
  }
  tail();
  return { verb: "Changed", title: "The plan changed", lesson: "", effects, where: null, touched: [] };
}

/**
 * Why MRP suggests an order, in the planner's own numbers: the demand it saw for the item up to
 * the week the order is needed. Demand from other jobs is what makes a part worth buying.
 */
export function whyOrdered(
  item: {
    itemId?: string;
    rows: { orderDemand: number; forecastDemand: number; dependentDemand: number; openSupply?: number }[];
    plannedOrders?: { week: number; quantity: number }[];
  },
  order: { week: number },
  /** What is on the shelf now, and whether the item is made here or bought. With it the reason shows its sum. */
  have?: { onHand: number; made: boolean }
): string {
  // Firm demand for something the shop sells is customer orders; for a part it is jobs already released.
  const sold = item.itemId === undefined || (SELLABLE as readonly string[]).includes(item.itemId);
  const upTo = item.rows.slice(0, Math.max(0, order.week) + 1);
  const sum = (pick: (row: (typeof upTo)[number]) => number) =>
    Math.round(upTo.reduce((total, row) => total + pick(row), 0));
  const customers = sum((row) => row.orderDemand);
  const parts = sum((row) => row.dependentDemand);
  const forecast = sum((row) => row.forecastDemand);
  const reasons = [
    customers > 0 ? (sold ? `customers ordered ${customers}` : `jobs you started need ${customers} as parts`) : "",
    parts > 0 ? `${sold ? "jobs" : "jobs still to start"} need ${parts} as parts` : "",
    forecast > 0 ? `the forecast expects ${forecast}` : ""
  ].filter(Boolean);
  if (reasons.length === 0) return "It keeps enough on the shelf.";
  const text =
    reasons.length === 1 ? reasons[0]! : `${reasons.slice(0, -1).join(", ")} and ${reasons[reasons.length - 1]}`;
  if (!have) return `By then ${text}. What you have and what is on the way do not cover that.`;
  // The planner's sum, said out loud: what is needed, less the shelf and what is already coming.
  const coming = sum((row) => row.openSupply ?? 0);
  const onHand = Math.round(have.onHand);
  const gap = customers + parts + forecast - onHand - coming;
  const earlier = Math.round(
    (item.plannedOrders ?? [])
      .filter((other) => other.week < order.week)
      .reduce((total, other) => total + other.quantity, 0)
  );
  const orNone = (n: number) => (n === 0 ? "none" : String(n));
  const stock = `You have ${orNone(onHand)} on the shelf and ${orNone(coming)} ${have.made ? "being made" : "on the way"}`;
  if (gap <= 0) return `By then ${text}. ${stock}, which leaves too few spare on the shelf.`;
  return `By then ${text}. ${stock}, so you are ${gap} short${earlier > 0 ? `; earlier tickets cover ${Math.min(earlier, gap)} of that` : ""}.`;
}

export type StationCapacity = {
  /** A station, or its second machine. */
  stationId: Place;
  /** Names of the people there on each day, Monday to Saturday. */
  crew: string[][];
  /** Hours this week with somebody at the station. */
  hours: number;
  /** Hours of this week the schedule fills with work. */
  booked: number;
  /** Hours of released work for this station that the schedule places after this week, or cannot place. */
  later: number;
  /** Monday to Saturday: the hours somebody is there that day, and the hours of them the schedule fills. */
  days: { hours: number; booked: number }[];
};

/**
 * Each station's week as a planner reads it: who is there, the hours that gives,
 * and how much of the released work fits in them. Work that does not fit is the queue.
 */
export function stationCapacity(state: GameState): StationCapacity[] {
  const schedule = weekSchedule(state);
  const end = schedule.now + 7 * DAY_MS;
  const staffed = staffedHours(state, schedule);
  const within = (windows: { start: number; end: number }[], from: number, to: number) =>
    windows.reduce((sum, open) => sum + Math.max(0, Math.min(open.end, to) - Math.max(open.start, from)), 0) / HOUR_MS;
  return places(state).map((stationId) => {
    const windows = staffed[stationId] ?? [];
    // Work the schedule placed counts where it was placed; work it could not place waits at the first machine.
    const here = (op: { workCenterId: string | null; processId: string; start: number | null }) =>
      op.start === null || !op.workCenterId ? op.processId === stationId : op.workCenterId === stationId;
    let booked = 0;
    let later = 0;
    const dayRows = [0, 1, 2, 3, 4, 5].map((day) => ({
      hours: within(windows, schedule.now + day * DAY_MS, schedule.now + (day + 1) * DAY_MS),
      booked: 0
    }));
    for (const op of schedule.operations) {
      if (!here(op) || op.durationHours <= 0) continue;
      if (op.start === null || op.end === null) {
        later += op.durationHours;
        continue;
      }
      dayRows.forEach((day, index) => {
        const from = schedule.now + index * DAY_MS;
        day.booked += within(windows, Math.max(op.start!, from), Math.min(op.end!, from + DAY_MS));
      });
      const all = within(windows, op.start, op.end);
      const now = within(windows, op.start, Math.min(op.end, end));
      booked += now;
      // The part of the step past Sunday, in the hours one person takes for it.
      later += all <= 0 ? op.durationHours : op.durationHours * (1 - now / all);
    }
    return {
      stationId,
      crew: [0, 1, 2, 3, 4, 5].map((day) => crewAt(state, stationId, day).map((id) => PERSON_NAME[id])),
      hours: within(windows, schedule.now, end),
      booked,
      later,
      days: dayRows
    };
  });
}
