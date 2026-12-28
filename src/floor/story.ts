// SPDX-License-Identifier: AGPL-3.0-only
// The week that ran, told as the things that happened and when. Pure: it reads
// the report and adds nothing to it. Every charge of the week belongs to one
// beat, so the cash shown while the week plays ends at the report's own total.
import { DAY_MS, dayLabel, dayToMs, HOUR_MS, msToDay } from "../game/dates.ts";
import type { WeekReport } from "../game/types.ts";
import { count } from "../game/words.ts";
import { placeName, STATION_NAME, type StationId } from "../game/world.ts";
import { playRange } from "./playback.ts";

export type Beat = {
  key: string;
  /** Epoch ms, inside the played range. */
  at: number;
  tone: "good" | "bad" | "plain";
  title: string;
  /** Why it happened, and which of the player's moves is behind it. */
  detail: string;
  /** The station or floor spot it happened at. */
  where: string | null;
  /** Money this beat moved; 0 for most. */
  amount: number;
  /** True for the routine steps of a job, shown smaller. */
  minor: boolean;
  /** The job the line is about, when the title starts with its name: the list shows it heavier than the rest. */
  subject?: string;
  /** A job step's work, kept apart from the words so the list can set it out: what is made and how long it takes. */
  work?: StepWork;
};

export type StepWork = {
  /** The step's name, such as "Assemble". */
  step: string;
  /** What the job makes and how many, when this one visit does the whole step. */
  made?: { name: string; quantity: number };
  /** Open hours the whole step takes at the station, when this one visit does it. Closed hours are left out. */
  hours?: number;
  /** People working the step together, when more than one. */
  people?: number;
};

/**
 * A change the player made with the clock stopped, and when. One that costs money names its charge,
 * so the line the charge gives is told at that time; one that costs nothing brings its own line.
 */
export type Midweek = { at: number; charge?: string; title?: string; where?: string | null };

const RECEIPT_HOUR = 10.5;
const SHIP_HOUR = 13;
const station = (id: string) => placeName(id);
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

/**
 * The beats of one week, in the order they happen.
 * @param nameOf - what to call an item.
 */
export function weekStory(
  report: WeekReport,
  nameOf: (itemId: string) => string = (id) => id,
  midweek: Midweek[] = []
): Beat[] {
  const { start, end } = playRange(report);
  const beats: Omit<Beat, "key">[] = [];
  const add = (beat: Partial<Beat> & { at: number; title: string }) =>
    beats.push({ tone: "plain", detail: "", where: null, amount: 0, minor: false, ...beat });
  const firstStation = (jobId: string) => report.slots.find((slot) => slot.jobId === jobId)?.stationId ?? null;

  const left = [...report.charges];
  /** Takes the first charge whose label matches out of the list. */
  const take = (match: (label: string) => boolean) => {
    const index = left.findIndex((charge) => match(charge.label));
    return index < 0 ? null : left.splice(index, 1)[0]!;
  };

  // The moves the player paid for, as the week opens.
  // The loop takes charges out of `left`, so it walks a copy.
  // oxlint-disable-next-line unicorn/no-useless-spread
  for (const charge of [...left]) {
    const shift = /^(Saturday|Evening) shift, (.+)$/.exec(charge.label);
    const rush = /^(.+) made ASAP$/.exec(charge.label);
    const expedite = /^Sooner delivery of (\S+)$/.exec(charge.label);
    if (!shift && !rush && !expedite) continue;
    left.splice(left.indexOf(charge), 1);
    // A move made on Monday's plan opens the week. One made with the clock stopped is told when it was made.
    const at = midweek.find((move) => move.charge === charge.label)?.at ?? start;
    if (shift) {
      const id = Object.keys(STATION_NAME).find((key) => STATION_NAME[key as StationId] === shift[2]) ?? null;
      add({
        at,
        title: `${shift[1]} shift booked at the ${shift[2]}`,
        detail: `Your move. The ${shift[2]} is open longer this week.`,
        where: id,
        amount: charge.amount
      });
    } else if (rush) {
      add({
        at,
        title: `${rush[1]} is ASAP`,
        detail: "Your move. It goes ahead of every job with a date at each station.",
        where: firstStation(rush[1]!),
        amount: charge.amount
      });
    } else if (expedite) {
      add({
        at,
        title: `${expedite[1]} comes sooner`,
        detail: "Your move. The supplier brings it up to a week sooner.",
        where: "dock",
        amount: charge.amount
      });
    }
  }

  // A weekday with nobody at a station: one line for each run of such days. An empty station with no
  // work for it holds nothing up, so it is not told. A week saved before `workUntil` existed tells them all.
  const workUntil = (report as Partial<WeekReport>).workUntil;
  for (const [stationId, days] of Object.entries(report.crew)) {
    for (let day = 0; day < 5; day++) {
      if ((days[day] ?? []).length > 0 || (day > 0 && (days[day - 1] ?? []).length === 0)) continue;
      if (workUntil && (workUntil[stationId] ?? 0) <= report.start + day * DAY_MS + 8 * HOUR_MS) continue;
      let last = day;
      while (last < 4 && (days[last + 1] ?? []).length === 0) last += 1;
      const from = dayLabel(msToDay(report.start + day * DAY_MS)).slice(0, 3);
      const to = dayLabel(msToDay(report.start + last * DAY_MS)).slice(0, 3);
      add({
        at: report.start + day * DAY_MS + 8 * HOUR_MS,
        tone: "bad",
        title: `Nobody at the ${station(stationId)}${last > day ? `, ${from} to ${to}` : ""}`,
        detail: "It makes nothing while it stands empty. Jobs that need it wait for someone trained on it.",
        where: stationId
      });
    }
  }

  if (report.down) {
    const name = station(report.down.stationId);
    add({
      at: start,
      tone: "bad",
      title: `The ${name} is broken`,
      detail: `Nothing runs on it until ${dayLabel(msToDay(report.down.until))}. Jobs that need it wait.`,
      where: report.down.stationId
    });
    if (report.down.until < end) {
      add({
        at: report.down.until,
        tone: "good",
        title: `The ${name} is repaired`,
        detail: "Its queue starts to move.",
        where: report.down.stationId
      });
    }
  }

  // Each operation, as its station takes it.
  for (const slot of report.slots) {
    if (slot.start < start) continue;
    const blocker = report.slots.find(
      (other) => other.stationId === slot.stationId && other.jobId !== slot.jobId && other.end === slot.start
    );
    // The time on a product's page is for one; a job for several takes that many times as long.
    const made = report.completed.find((job) => job.jobId === slot.jobId);
    const whole = report.slots.filter((other) => other.operationId === slot.operationId).length === 1 && slot.finished;
    // Only the hours the station was open count: a step that runs past the shift's end waits out the night.
    const hours =
      (report.openHours[slot.stationId] ?? []).reduce(
        (sum, open) => sum + Math.max(0, Math.min(open.end, slot.end) - Math.max(open.start, slot.start)),
        0
      ) / HOUR_MS;
    const work: StepWork =
      made && whole
        ? {
            step: slot.name,
            made: { name: nameOf(made.itemId), quantity: made.quantity },
            hours,
            ...(slot.operators.length > 1 ? { people: slot.operators.length } : {})
          }
        : { step: slot.name };
    add({
      at: slot.start,
      title: `${slot.jobId} starts on the ${station(slot.stationId)}`,
      subject: slot.jobId,
      work,
      detail: blocker ? `It waited for ${blocker.jobId}, which was ahead of it in line.` : "The station was free.",
      where: slot.stationId,
      minor: true
    });
  }
  for (const slot of report.slots) {
    if (slot.finished) continue;
    add({
      at: end,
      title: `${slot.jobId} is still on the ${station(slot.stationId)}`,
      subject: slot.jobId,
      detail: "The week ended before this step did. It carries on next Monday.",
      where: slot.stationId,
      minor: true
    });
  }

  for (const done of report.completed) {
    const at = Math.max(done.at, dayToMs(done.day) + 8 * HOUR_MS);
    const where = [...report.slots].reverse().find((slot) => slot.jobId === done.jobId)?.stationId ?? "stock";
    add({
      at,
      tone: "good",
      title: `${done.jobId} is finished`,
      subject: done.jobId,
      detail: `${count(done.quantity, nameOf(done.itemId))} ${done.quantity === 1 ? "goes" : "go"} to the shelf.`,
      where
    });
    for (;;) {
      const freight = take((label) => label.startsWith("Flown in:") && label.endsWith(`for ${done.jobId}`));
      if (!freight) break;
      add({
        at: at + 60_000,
        tone: "bad",
        title: `Parts flown in for ${done.jobId}`,
        detail: `${freight.label.replace(/^Flown in: /, "").replace(` for ${done.jobId}`, "")}. The job ran before its parts were on the shelf, so they were flown in at 3 times the price. Order the parts sooner.`,
        where: "dock",
        amount: freight.amount
      });
    }
  }
  for (const stuck of report.waiting) {
    const last = [...report.slots].reverse().find((slot) => slot.jobId === stuck.jobId);
    add({
      at: last ? last.end : end,
      tone: "bad",
      title: `${stuck.jobId} waits for ${nameOf(stuck.itemId)}`,
      subject: stuck.jobId,
      detail: `Its work is done, but the ${nameOf(stuck.itemId)} it needs is made here and is not finished. Start that job first.`,
      where: last?.stationId ?? null
    });
  }

  for (const receipt of report.received) {
    const paid = take((label) => label.startsWith("Paid for") && label.endsWith(`(${receipt.poId})`));
    add({
      at: dayToMs(receipt.day) + RECEIPT_HOUR * HOUR_MS,
      title: `Truck in: ${count(receipt.quantity, nameOf(receipt.itemId))}`,
      detail: `${receipt.poId} arrived and was paid for. It is on the shelf now.`,
      where: "dock",
      amount: paid?.amount ?? 0
    });
  }

  for (const shipment of report.shipped) {
    const paid = take((label) => label.startsWith(`${shipment.customer} paid for ${shipment.orderId}`));
    add({
      at: dayToMs(shipment.day) + SHIP_HOUR * HOUR_MS,
      tone: shipment.lateDays === 0 ? "good" : "bad",
      title:
        shipment.lateDays === 0
          ? `Shipped to ${shipment.customer}, on time`
          : `Shipped to ${shipment.customer}, ${plural(shipment.lateDays, "day")} late`,
      detail:
        shipment.lateDays === 0
          ? `${count(shipment.quantity, nameOf(shipment.itemId))}. Full price, and goodwill goes up.`
          : `${count(shipment.quantity, nameOf(shipment.itemId))}. Each late day took 10% off the price, and goodwill goes down.`,
      where: "ship",
      amount: paid?.amount ?? 0
    });
  }

  // What is settled when the week closes.
  for (const lost of report.cancelled) {
    const penalty = take((label) => label.startsWith("Penalty:") && label.includes(lost.orderId));
    add({
      at: end,
      tone: "bad",
      title: `${lost.customer} gave up on ${lost.orderId}`,
      detail: "The order waited too long. You pay a penalty and lose goodwill.",
      where: "ship",
      amount: penalty?.amount ?? 0
    });
  }
  for (const call of report.calls) {
    const bonus = take((label) => label.startsWith(`Guessed ${call.jobId} `));
    add({
      at: end,
      tone: bonus ? "good" : "plain",
      title: bonus ? `Your guess for ${call.jobId} was close` : `Your guess for ${call.jobId} missed`,
      detail: `You said ${dayLabel(call.called)}. It finished ${call.actual ? dayLabel(call.actual) : "on no day this week"}.`,
      where: null,
      amount: bonus?.amount ?? 0
    });
  }
  const holding = take((label) => label === "Cost of keeping stock");
  if (holding) {
    add({
      at: end,
      tone: "plain",
      title: "Cost of keeping stock",
      detail: "Everything on the shelf costs 4% of its value each week. Making or buying too early costs money.",
      where: "stock",
      amount: holding.amount
    });
  }
  for (const charge of left) {
    add({ at: end, tone: charge.amount < 0 ? "bad" : "good", title: charge.label, where: null, amount: charge.amount });
  }

  for (const move of midweek) {
    if (move.charge === undefined && move.title)
      add({ at: move.at, title: move.title, detail: "Your move, with the clock stopped.", where: move.where ?? null });
  }

  return beats
    .map((beat, index) => ({ ...beat, at: Math.min(end, Math.max(start, beat.at)), index }))
    .sort((a, b) => a.at - b.at || a.index - b.index)
    .map(({ index, ...beat }) => ({ ...beat, key: `${report.week}:${index}` }));
}

export type StationNow = {
  /**
   * running: at work. paused: mid-step but closed for the night. idle: staffed with nothing to do.
   * unstaffed: shop hours on a weekday, and nobody is assigned here. closed, down: as named.
   */
  state: "running" | "paused" | "idle" | "closed" | "down" | "unstaffed";
  /** The people at the station on this day, by name. */
  crew: string[];
  /** The job on the station, if one is. */
  jobId: string | null;
  /** The step being done, such as "Weld". */
  step: string | null;
  /** How far through the step the station is, 0 to 1. */
  share: number;
  /** Jobs that have arrived and wait their turn here. */
  waiting: string[];
  /** When a closed or broken station opens again, if it does this week. */
  opensAt: number | null;
  /** The next job this station will take, when, and the station that job is at now (null: not on a station). */
  next: { jobId: string; at: number; from: string | null } | null;
};

/**
 * How far through a step a station is at `t`, 0 to 1, counted in the hours it is open: a step that
 * runs over a night is no further on in the morning than it was at closing time.
 */
export function workedShare(windows: { start: number; end: number }[], start: number, end: number, t: number): number {
  const worked = (until: number) =>
    windows.reduce((sum, open) => sum + Math.max(0, Math.min(open.end, until) - Math.max(open.start, start)), 0);
  const whole = worked(end);
  if (whole <= 0) return end > start ? Math.min(1, Math.max(0, (t - start) / (end - start))) : 0;
  return Math.min(1, Math.max(0, worked(t) / whole));
}

/** What every station is doing at instant `t` of the week in `report`. */
export function stationsAt(report: WeekReport, t: number): Record<string, StationNow> {
  const now: Record<string, StationNow> = {};
  for (const [stationId, windows] of Object.entries(report.openHours)) {
    const down = report.down?.stationId === stationId && t < report.down.until;
    const open = windows.some((window) => t >= window.start && t < window.end);
    const slot = report.slots.find((s) => s.stationId === stationId && t >= s.start && t < s.end) ?? null;
    // A job waits here once its step before this one is done, until this station takes it.
    const waiting = report.slots
      .filter((s) => s.stationId === stationId && s.start > t)
      .filter((s) => {
        const earlier = report.slots.filter((other) => other.jobId === s.jobId && other.start < s.start);
        return earlier.every((other) => other.end <= t);
      })
      .map((s) => s.jobId);
    const reopens = windows.find((window) => window.start > t)?.start ?? null;
    const day = Math.floor((t - report.start) / DAY_MS);
    const crew = report.crew[stationId]?.[day] ?? [];
    const hour = ((t - report.start) % DAY_MS) / HOUR_MS;
    const unstaffed = !open && !down && crew.length === 0 && day >= 0 && day < 5 && hour >= 8 && hour < 16;
    const coming = report.slots
      .filter((s) => s.stationId === stationId && s.start > t)
      .sort((a, b) => a.start - b.start)[0];
    const busyAt = coming
      ? report.slots.find((s) => s.jobId === coming.jobId && s.stationId !== stationId && t >= s.start && t < s.end)
      : undefined;
    now[stationId] = {
      state: down ? "down" : unstaffed ? "unstaffed" : slot ? (open ? "running" : "paused") : open ? "idle" : "closed",
      crew,
      jobId: slot?.jobId ?? null,
      step: slot?.name ?? null,
      share: slot ? workedShare(windows, slot.start, slot.end, t) : 0,
      waiting: [...new Set(waiting)],
      opensAt: down ? Math.max(report.down!.until, t) : open ? null : reopens,
      next: coming ? { jobId: coming.jobId, at: coming.start, from: busyAt?.stationId ?? null } : null
    };
  }
  return now;
}

export type StationLoad = {
  stationId: string;
  /** Hours the station was open in the week, and the hours of those it worked. */
  open: number;
  busy: number;
  /** busy / open, 0 when it never opened. */
  share: number;
};

/** How hard each station worked in the week. The busiest one is the week's bottleneck. */
export function stationLoads(report: WeekReport): StationLoad[] {
  return Object.entries(report.openHours).map(([stationId, windows]) => {
    let open = 0;
    let busy = 0;
    for (const window of windows) {
      open += window.end - window.start;
      for (const slot of report.slots) {
        if (slot.stationId !== stationId) continue;
        busy += Math.max(0, Math.min(slot.end, window.end) - Math.max(slot.start, window.start));
      }
    }
    return { stationId, open: open / HOUR_MS, busy: busy / HOUR_MS, share: open === 0 ? 0 : busy / open };
  });
}

/** How wide an hour with every station shut is drawn, against an hour with one open. */
const SHUT_WIDTH = 0.12;

export type TimeAxis = {
  /** Where an instant sits along the week's timeline, 0 to 1. */
  toShare: (t: number) => number;
  /** The instant at a place along the timeline. */
  toTime: (share: number) => number;
};

/**
 * The week's timeline gives its room to the hours the shop is open: nights and closed days are
 * drawn narrow, so the steps on each station are wide enough to read.
 */
export function timeAxis(report: WeekReport): TimeAxis {
  const { start, end } = playRange(report);
  const edges = new Set<number>([start, end]);
  const windows = Object.values(report.openHours).flat();
  for (const window of windows) {
    for (const edge of [window.start, window.end]) if (edge > start && edge < end) edges.add(edge);
  }
  const marks = [...edges].sort((a, b) => a - b);
  // Each stretch between two marks is either open somewhere or shut everywhere.
  const stretches = marks.slice(0, -1).map((from, index) => {
    const to = marks[index + 1]!;
    const open = windows.some((window) => window.start <= from && window.end >= to);
    return { from, to, width: (to - from) * (open ? 1 : SHUT_WIDTH) };
  });
  const total = stretches.reduce((sum, stretch) => sum + stretch.width, 0);
  return {
    toShare: (t) => {
      if (total === 0) return 0;
      let before = 0;
      for (const stretch of stretches) {
        if (t <= stretch.from) break;
        if (t >= stretch.to) before += stretch.width;
        else before += (stretch.width * (t - stretch.from)) / (stretch.to - stretch.from);
      }
      return Math.min(1, before / total);
    },
    toTime: (share) => {
      let left = Math.min(1, Math.max(0, share)) * total;
      for (const stretch of stretches) {
        if (left <= stretch.width)
          return stretch.from + (stretch.width === 0 ? 0 : (left / stretch.width) * (stretch.to - stretch.from));
        left -= stretch.width;
      }
      return end;
    }
  };
}
