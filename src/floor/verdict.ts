// SPDX-License-Identifier: AGPL-3.0-only
// The week's result, told as causes: what the player did or left undone, what it
// led to, and what to try next. It reads the week's report; it decides nothing.
import type { WeekReport } from "../game/types.ts";
import { baseOf, MACHINE_PACED, placeName } from "../game/world.ts";
import { stationLoads } from "./story.ts";

export type Lesson = {
  /** A note is neither: something to know that nobody did wrong. */
  tone: "good" | "bad" | "note";
  /** What happened, in one line. */
  title: string;
  /** Why it happened: the planning rule at work. */
  why: string;
  /** What to do about it next week. Empty when nothing needs doing. */
  next: string;
  /** Dollars it earned or cost, when the report names them. */
  amount: number;
};

/** A station counts as full when it worked this share of its open hours. */
const FULL = 0.85;
/** Overtime that left a station this idle bought nothing. */
const IDLE = 0.6;
/** A holding cost below this is not worth a lesson. */
const HOLDING_WORTH_SAYING = 80;
const WEEKDAY = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];

const money = (value: number) => `$${Math.abs(Math.round(value)).toLocaleString("en-US")}`;
const count = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;
const stationName = (id: string) => placeName(id);
const sumOf = (report: WeekReport, match: (label: string) => boolean) =>
  report.charges.filter((charge) => match(charge.label)).reduce((sum, charge) => sum + charge.amount, 0);

/**
 * The few things that decided the week, the costliest first.
 * `leftUnreleased` is how many suggestions were due and not released when the week ran.
 * `closed` says the run ended with this week, when every unkept promise is counted.
 * `pastDue` is how many open orders are past their due day as the next week starts.
 */
/** What gets more out of a full station besides longer hours: hands where the work is hand work, a machine where the machine sets the pace. */
const moreHands = (stationId: string) =>
  (MACHINE_PACED as readonly string[]).includes(baseOf(stationId))
    ? "rent a second machine for it"
    : "put a second person on it";

export function weekVerdict(
  report: WeekReport,
  leftUnreleased: number,
  closed = false,
  pastDue = 0,
  nameOf: (itemId: string) => string = (id) => id
): Lesson[] {
  const loads = stationLoads(report);
  const full = loads.filter((load) => load.share >= FULL).sort((a, b) => b.share - a.share)[0];
  const bad: Lesson[] = [];
  const good: Lesson[] = [];

  // What to do about work that ran late depends on whether a station was out of hours.
  const lateAdvice = full
    ? `The ${stationName(full.stationId)} worked ${Math.round(full.share * 100)}% of its open hours, so it held everything else up. Add a Saturday or evenings there, or ${moreHands(full.stationId)}.`
    : "No station was full, so hours were not the problem: the work started too late. Start each job in the week its ticket says “Do it now”.";

  const late = report.shipped.filter((order) => order.lateDays > 0);
  if (late.length > 0) {
    const worst = late.reduce((top, order) => (order.lateDays > top.lateDays ? order : top));
    bad.push({
      tone: "bad",
      title:
        late.length === 1
          ? `${worst.customer}’s order shipped ${count(worst.lateDays, "day", "days")} late`
          : `${late.length} orders shipped late, the worst by ${count(worst.lateDays, "day", "days")}`,
      why: "Each late day takes 10% off the price and costs goodwill.",
      next: lateAdvice,
      // The report gives what was paid, not what was lost; the days are the measure.
      amount: 0
    });
  }

  if (report.cancelled.length > 0) {
    const lost = sumOf(report, (label) => label.startsWith("Penalty"));
    bad.push({
      tone: "bad",
      title: closed
        ? `${count(report.cancelled.length, "order was", "orders were")} still not shipped when the run closed`
        : report.cancelled.length === 1
          ? `${report.cancelled[0]!.customer} gave up waiting`
          : `${report.cancelled.length} customers gave up waiting`,
      why: closed
        ? "At the close every order past its due day counts as a broken promise, with a penalty and a large drop in goodwill."
        : "An order two weeks past its due day is lost, with a penalty and a large drop in goodwill.",
      next: `${lateAdvice} If an order cannot be made in time, decline it the week it arrives: that costs far less.`,
      amount: lost
    });
  }

  if (pastDue > 0 && !closed) {
    bad.push({
      tone: "bad",
      title: `${count(pastDue, "order is", "orders are")} past the due day and not shipped`,
      why: "Each one loses 10% of its price for every day it is late. Two weeks late, the customer leaves and you pay a penalty.",
      next: lateAdvice,
      amount: 0
    });
  }

  const freight = sumOf(report, (label) => label.startsWith("Flown in"));
  if (freight < 0) {
    bad.push({
      tone: "bad",
      title: `Parts were flown in for ${money(freight)}`,
      why: "A job reached a step that needs a part, and the part was not on the shelf. The shop paid a premium to get it the same day.",
      next: "Press “Order parts” in the week the ticket says “Do it now”. If a truck lands after its job starts, pay the smaller fee to bring it in sooner.",
      amount: freight
    });
  }

  // A job whose own hours are done cannot be finished without the part the shop makes for it.
  // Its station was busy with it all the same, so this explains a full station better than its hours do.
  if (report.waiting.length > 0) {
    const parts = [...new Set(report.waiting.map((stuck) => nameOf(stuck.itemId)))];
    bad.push({
      tone: "bad",
      title:
        report.waiting.length === 1
          ? `${report.waiting[0]!.jobId} could not be finished: its ${parts[0]} was not made yet`
          : `${report.waiting.length} jobs could not be finished: their ${parts.join(" and ")} ${parts.length === 1 ? "was" : "were"} not made yet`,
      why: "A job that uses a part made here can only be finished after that part's own job is. Until then its work stands on the floor and nothing ships.",
      next: "Start the ticket for the made part first. Each ticket says what it is for, so you can see which job waits on it.",
      amount: 0
    });
  }

  if (leftUnreleased > 0) {
    bad.push({
      tone: "bad",
      title: `${count(leftUnreleased, "ticket was", "tickets were")} left undone`,
      why: "A ticket is only a suggestion. Nothing is made or bought until you press its button, so that work now starts a week later.",
      next: "Before you run the week, do every ticket marked “Do it now”.",
      amount: 0
    });
  }

  for (const [stationId, days] of Object.entries(report.crew)) {
    const empty = days.slice(0, 5).flatMap((names, day) => (names.length === 0 ? [WEEKDAY[day]!] : []));
    // With no job on the floor at all, an empty station cost nothing.
    const hadWork = report.slots.length > 0 || report.waiting.length > 0;
    if (empty.length === 0 || !hadWork) continue;
    bad.push({
      tone: "bad",
      title: `The ${stationName(stationId)} stood empty ${empty.length === 5 ? "all week" : `on ${empty.join(", ")}`}`,
      why: "A station makes nothing on a day with nobody at it, however long it is open.",
      next: "On the People page, move someone trained on it there for those days.",
      amount: 0
    });
  }

  for (const charge of report.charges) {
    const shift = /^(Saturday|Evening) shift, (.+)$/.exec(charge.label);
    if (!shift) continue;
    const load = loads.find((entry) => stationName(entry.stationId) === shift[2]);
    if (!load || load.share >= IDLE) continue;
    bad.push({
      tone: "bad",
      title: `Overtime at the ${shift[2]} bought nothing`,
      why: `It had work for only ${Math.round(load.share * 100)}% of its open hours, so the extra hours stood idle.`,
      next: "Add hours only at a station where jobs are waiting. The People page shows which station has more work than hours.",
      amount: charge.amount
    });
  }

  const onTime = report.shipped.filter((order) => order.lateDays === 0);
  if (onTime.length > 0) {
    good.push({
      tone: "good",
      title: `${count(onTime.length, "order", "orders")} shipped on time`,
      why: "The job was started early enough, its parts were there, and its stations had the hours.",
      next: "",
      amount: onTime.reduce((sum, order) => sum + order.paid, 0)
    });
  }
  const bonus = report.calls.reduce((sum, call) => sum + call.bonus, 0);
  if (bonus > 0) {
    good.push({
      tone: "good",
      title: `Your finish-day guesses earned ${money(bonus)}`,
      why: "You read the line of jobs right: a job finishes when its last station is done with it.",
      next: "",
      amount: bonus
    });
  }
  if (bad.length === 0 && good.length === 0) {
    good.push({
      tone: "good",
      title: "A quiet week",
      why: "Nothing shipped and nothing went wrong. Jobs started now ship in the weeks ahead.",
      next: "",
      amount: 0
    });
  }

  // The costliest faults first; a fault with no price keeps the order it was found in.
  bad.sort((a, b) => a.amount - b.amount);
  // An idle floor explains everything else, so it leads.
  if (report.slots.length === 0) {
    bad.unshift({
      tone: "bad",
      title: "Nothing was made this week",
      why: "No job was on the floor, so every station stood idle.",
      next: "On the Tickets page, press “Start job” on a MAKE ticket. It becomes a job and waits its turn at the stations.",
      amount: 0
    });
  }
  const notes: Lesson[] = [];
  // A full station that made nothing late yet is the warning a newcomer needs before it does.
  const lateAlready = late.length > 0 || report.cancelled.length > 0 || (pastDue > 0 && !closed);
  if (full && !lateAlready) {
    const behind = report.waiting.length;
    notes.push({
      tone: "note",
      title: `The ${stationName(full.stationId)} had no hours to spare`,
      why: `It worked ${Math.round(full.share * 100)}% of its open hours${behind > 0 ? `, and ${count(behind, "job is", "jobs are")} still waiting on the floor` : ""}. The whole shop ships only as fast as this station works.`,
      next: `Work that does not fit rolls into the next week and ships late. Add a Saturday or evenings there, or ${moreHands(full.stationId)}, before that happens.`,
      amount: 0
    });
  }
  // Stock is partly what the shop opened with, so it is a note, said only in a week with little else to learn.
  const holding = sumOf(report, (label) => label === "Cost of keeping stock");
  if (holding <= -HOLDING_WORTH_SAYING && bad.length === 0 && notes.length === 0) {
    notes.push({
      tone: "note",
      title: `Stock on the shelf cost ${money(holding)}`,
      why: "Every part and bike on the shelf at the end of the week costs a share of its value.",
      next: "That is worth paying for parts a job needs soon. It is wasted on anything made or bought ahead of its week.",
      amount: holding
    });
  }
  const faults = bad.slice(0, 3);
  const wins = good.slice(0, faults.length >= 3 ? 1 : 2);
  // A week with nothing wrong opens with what went right.
  return faults.length > 0 ? [...faults, ...notes.slice(0, 1), ...wins] : [...wins, ...notes.slice(0, 1)];
}
