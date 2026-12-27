// SPDX-License-Identifier: AGPL-3.0-only
// What the floor looks like at one instant of a week that has run. Pure: the
// same report and instant always give the same picture, so playback can be
// paused, sped up or tested without a screen.
import { DAY_MS, dayToMs, HOUR_MS } from "../game/dates.ts";
import type { WeekReport } from "../game/types.ts";

export type Point = [number, number];

/** Where things are on the floor, in metres. `art/factory.py` writes it. */
export type Layout = {
  stations: Record<
    string,
    {
      at: Point;
      in: Point;
      out: Point;
      work: [number, number, number];
      /** Where a second and a third person stand: x, y and the way they face, in radians from +x. */
      crew?: [number, number, number][];
    }
  >;
  spots: Record<string, Point>;
  /** The walkway carts keep to between places, as a floor y. */
  aisle: number;
  props: string[];
};

export type StationState = "idle" | "running" | "down";

export type Actor = {
  key: string;
  prop: string;
  x: number;
  y: number;
  alpha: number;
  /** The way a van points, in radians from the floor's x axis. A cart turns to follow its path. */
  heading?: number;
  /** The station whose line this cart stands in, and what orders that line: the cart being worked on, then the next to start. */
  queue?: string;
  rank?: number;
  /** Its place in that line: 0 is at the station, 1 is the first behind it. `lineUp` sets it. */
  wait?: number;
  /** True while the forklift has it on its forks: it goes where the forklift goes. */
  carried?: boolean;
};

export type Frame = {
  stations: Record<string, StationState>;
  /** How many people stand at each station. */
  crew: Record<string, number>;
  actors: Actor[];
  /** Where the forklift is. It moves only to fetch a load and put it away, so it stands still when the clock does. */
  forklift?: {
    x: number;
    y: number;
    /** The way it points, in radians from the floor's x axis. It backs away from a load, so this is not always the way it moves. */
    heading: number;
    /** How far its forks are raised, 0 on the floor to 1. */
    lift: number;
  };
  /** 0 in daylight, up to 1 in the middle of the night. */
  night: number;
  /** The time of day, 0 to 24, for where the sun stands. */
  hour: number;
};

/** Game time a cart takes between two places. Short enough to fit in the hours the clock runs at walking pace. */
const TRAVEL = 2.5 * HOUR_MS;
/** Game time the forklift takes from where it parks to a pick-up, and back from a drop. */
const FORK_LEAD = 1.25 * HOUR_MS;
/** Where the forklift stands when it has nothing to move. */
export const FORKLIFT_PARK: Point = [-4.8, 2.4];
/** A truck is unloaded this long after it backs in. */
const UNLOAD_AFTER = 0.25 * HOUR_MS;

/** Game time the forks take to raise a load, and to set it down. */
const FORK_LIFT_TIME = 0.5 * HOUR_MS;
/** Game time a load stands where it was set down before it is put on the shelf. */
const SET_DOWN_REST = 0.75 * HOUR_MS;
/** How far ahead of its own middle the forklift holds a load, in metres. */
export const FORK_REACH = 1.45;

/**
 * One load for the forklift. It stands at `from` from `appear`, is lifted at
 * `pick`, and is on the floor at `to` a `TRAVEL` later.
 */
type Trip = {
  key: string;
  prop: string;
  from: Point;
  to: Point;
  pick: number;
  /** When the load is first seen waiting at `from`; left out when a cart already stands there. */
  appear?: number;
  /** True when nothing else shows the load once it is down, so it rests there a moment and is then put away. */
  rests: boolean;
};

/** Where on a path something is, and the way the path runs there. */
function pose(path: Point[], k: number): { at: Point; heading: number; leg: number } {
  const lengths = path.slice(1).map((p, i) => Math.hypot(p[0] - path[i]![0], p[1] - path[i]![1]));
  let left = ease(k) * lengths.reduce((sum, length) => sum + length, 0);
  let heading = 0;
  for (let i = 0; i < lengths.length; i++) {
    const length = lengths[i]!;
    const a = path[i]!;
    const b = path[i + 1]!;
    if (length > 0) heading = Math.atan2(b[1] - a[1], b[0] - a[0]);
    if (left <= length || i === lengths.length - 1) {
      const share = length === 0 ? 0 : Math.min(1, left / length);
      return { at: [a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share], heading, leg: i };
    }
    left -= length;
  }
  return { at: path[0] ?? [0, 0], heading, leg: 0 };
}

/**
 * The trips one forklift can do: each needs it from `FORK_LEAD` before the
 * pick-up until it is parked again, and a trip that starts inside another is
 * left to a hand cart.
 */
export function forkliftTrips<T extends { pick: number }>(trips: T[]): T[] {
  const served: T[] = [];
  let freeAt = -Infinity;
  for (const trip of [...trips].sort((a, b) => a.pick - b.pick)) {
    if (trip.pick - FORK_LEAD < freeAt) continue;
    served.push(trip);
    freeAt = trip.pick + TRAVEL + FORK_LEAD;
  }
  return served;
}
/** Vans come and go inside the working day, so they are seen at walking pace. */
const RECEIPT_HOUR = 10.5;
const SHIP_HOUR = 12.5;

// ease in and out, so nothing starts or stops like a switch
const ease = (k: number) => {
  const c = Math.min(1, Math.max(0, k));
  return c * c * c * (c * (c * 6 - 15) + 10);
};

const lerp = (a: Point, b: Point, k: number): Point => {
  const e = ease(k);
  return [a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e];
};

/** A point `k` of the way along a path of straight legs, eased over the whole path. */
function along(path: Point[], k: number): Point {
  const lengths = path.slice(1).map((p, i) => Math.hypot(p[0] - path[i]![0], p[1] - path[i]![1]));
  let left = ease(k) * lengths.reduce((sum, length) => sum + length, 0);
  for (let i = 0; i < lengths.length; i++) {
    const length = lengths[i]!;
    if (left <= length || i === lengths.length - 1) {
      const share = length === 0 ? 0 : Math.min(1, left / length);
      const a = path[i]!;
      const b = path[i + 1]!;
      return [a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share];
    }
    left -= length;
  }
  return path[0]!;
}

function nightAt(t: number): number {
  const hour = ((t % DAY_MS) + DAY_MS) % DAY_MS / HOUR_MS;
  if (hour >= 7 && hour <= 18) return 0;
  const fromDay = hour < 7 ? 7 - hour : hour - 18;
  return Math.min(1, fromDay / 3);
}

export type Span = { start: number; end: number };

/**
 * The stretches of a week worth watching at walking pace: the hours a station
 * is open or a van is in, with time either side for carts to come and go.
 * Sorted, and merged where they touch.
 */
export function watchSpans(report: WeekReport): Span[] {
  const spans: Span[] = Object.values(report.openHours)
    .flat()
    // Carts roll in before a station opens and away after it shuts, so both are watched too.
    .map((open) => ({ start: open.start - TRAVEL - 0.25 * HOUR_MS, end: open.end + TRAVEL }));
  const van = (day: string, hour: number) => {
    const arrive = dayToMs(day) + hour * HOUR_MS;
    spans.push({ start: arrive - 2.5 * HOUR_MS, end: arrive + 5 * HOUR_MS });
  };
  for (const receipt of report.received) van(receipt.day, RECEIPT_HOUR);
  for (const shipment of report.shipped) van(shipment.day, SHIP_HOUR);
  const merged: Span[] = [];
  for (const span of spans.sort((a, b) => a.start - b.start)) {
    const start = Math.max(report.start, span.start);
    const end = Math.min(report.end, span.end);
    if (end <= start) continue;
    const last = merged[merged.length - 1];
    if (last && start <= last.end) last.end = Math.max(last.end, end);
    else merged.push({ start, end });
  }
  return merged;
}

/** The instants playback runs between: it stops when nothing is left to watch. */
export function playRange(report: WeekReport): { start: number; end: number; spans: Span[] } {
  const spans = watchSpans(report);
  const last = spans[spans.length - 1];
  return { start: report.start, end: last ? last.end : report.start + HOUR_MS, spans };
}

type Visit = { stationId: string; start: number; end: number; finished: boolean; slots: WeekReport["slots"] };

/**
 * Gives every cart standing at a station its place in the line there: the one
 * being worked on first, then the others in the order the station takes them.
 */
export function lineUp(actors: Actor[]): Actor[] {
  const lines = new Map<string, Actor[]>();
  for (const actor of actors) {
    if (actor.queue === undefined) continue;
    lines.set(actor.queue, [...(lines.get(actor.queue) ?? []), actor]);
  }
  for (const line of lines.values()) {
    line.sort((a, b) => (a.rank ?? 0) - (b.rank ?? 0) || a.key.localeCompare(b.key));
    line.forEach((actor, index) => {
      actor.wait = index;
    });
  }
  return actors;
}

/**
 * The floor at instant `t` (epoch ms) of the week in `report`.
 */
export function frameAt(
  report: WeekReport,
  layout: Layout,
  t: number
): Frame {
  const stations: Record<string, StationState> = {};
  const crew: Record<string, number> = {};
  for (const id of Object.keys(layout.stations)) {
    const open = (report.openHours[id] ?? []).some((w) => t >= w.start && t < w.end);
    const busy = report.slots.some((s) => s.stationId === id && t >= s.start && t < s.end);
    const down = report.down?.stationId === id && t < report.down.until;
    stations[id] = down ? "down" : open && busy ? "running" : "idle";
    // People are at their station while it is open, and go home when it shuts.
    crew[id] = open ? (report.crew[id]?.[Math.floor((t - report.start) / DAY_MS)]?.length ?? 0) : 0;
  }

  const actors: Actor[] = [];
  const stock = layout.spots.stock ?? [0, 0];

  // A cart goes down to the walkway, along it, and up to where it is going.
  const route = (a: Point, b: Point): Point[] => [a, [a[0], layout.aisle], [b[0], layout.aisle], b];

  const trips: Trip[] = [];
  const byJob = new Map<string, WeekReport["slots"]>();
  for (const slot of report.slots) {
    if (!layout.stations[slot.stationId]) continue;
    byJob.set(slot.jobId, [...(byJob.get(slot.jobId) ?? []), slot]);
  }
  for (const [jobId, slots] of byJob) {
    slots.sort((a, b) => a.start - b.start);
    // One visit to a station, however many shifts its step is spread over.
    const visits: Visit[] = [];
    for (const slot of slots) {
      const last = visits[visits.length - 1];
      if (last && last.stationId === slot.stationId) {
        last.slots.push(slot);
        last.end = slot.end;
        last.finished = slot.finished;
      } else visits.push({ stationId: slot.stationId, start: slot.start, end: slot.end, finished: slot.finished, slots: [slot] });
    }
    /** Where the cart is during a visit: it moves from the way in to the way out as the step is worked. */
    const within = (visit: Visit, at: number): Point => {
      const here = layout.stations[visit.stationId]!;
      // A step the week ends on stays at the way in, where next week finds it.
      if (!visit.finished) return here.in;
      const total = visit.slots.reduce((sum, slot) => sum + (slot.end - slot.start), 0);
      const worked = visit.slots.reduce((sum, slot) => sum + Math.max(0, Math.min(slot.end, at) - slot.start), 0);
      const share = total === 0 ? 1 : worked / total;
      return [here.in[0] + (here.out[0] - here.in[0]) * share, here.in[1] + (here.out[1] - here.in[1]) * share];
    };
    const first = visits[0]!;
    const last = visits[visits.length - 1]!;
    const done = report.completed.some((c) => c.jobId === jobId);
    const prop = layout.props.includes(first.slots[0]!.itemId) ? first.slots[0]!.itemId : "frame";
    // Finished work is carried to the shelf, and what a new job is made on is carried out from it.
    if (done && last.finished)
      trips.push({ key: `job:${jobId}`, prop, from: layout.stations[last.stationId]!.out, to: stock, pick: last.end, rests: true });
    if (first.start > report.start)
      trips.push({
        key: `job:${jobId}`,
        prop,
        from: stock,
        to: layout.stations[first.stationId]!.in,
        pick: first.start - TRAVEL,
        appear: first.start - TRAVEL - SET_DOWN_REST,
        rests: false
      });
    let at: Point | null = null;
    let alpha = 1;
    let queue: string | undefined;
    let rank: number | undefined;
    // A job that began in an earlier week is already waiting at its station.
    const carried = first.start <= report.start;
    if (t < first.start) {
      const k = (t - (first.start - TRAVEL)) / TRAVEL;
      if (carried) at = layout.stations[first.stationId]!.in;
      else if (k >= 0) {
        at = along(route(stock, layout.stations[first.stationId]!.in), k);
        // Full size for the trip: it grows in the first moment, where a shrunken cart would be a dot on the floor.
        alpha = Math.min(1, k * 14);
      }
    } else if (t >= last.end) {
      if (done && last.finished) {
        const k = (t - last.end) / TRAVEL;
        if (k < 1) {
          at = along(route(layout.stations[last.stationId]!.out, stock), k);
          alpha = Math.min(1, (1 - k) * 14);
        }
      } else {
        at = within(last, t);
        if (!last.finished) [queue, rank] = [last.stationId, last.start];
      }
    } else {
      for (let i = 0; i < visits.length; i++) {
        const visit = visits[i]!;
        if (t >= visit.end) continue;
        const before = visits[i - 1];
        // It leaves a station the moment its step there is done, and is always there before this one ends.
        const travel = before ? Math.min(TRAVEL, (visit.end - before.end) / 2) : 0;
        if (before && t < before.end + travel) {
          const from = layout.stations[before.stationId]!.out;
          at = along(route(from, within(visit, before.end + travel)), (t - before.end) / travel);
        } else {
          at = within(visit, t);
          [queue, rank] = [visit.stationId, t >= visit.start ? -1 : visit.start];
        }
        break;
      }
    }
    if (at) actors.push({ key: `job:${jobId}`, prop, x: at[0], y: at[1], alpha, queue, rank });
  }
  lineUp(actors);

  const dock = layout.spots.dock ?? [0, 0];
  const ship = layout.spots.ship ?? [0, 0];
  const receiptDays = [...new Set(report.received.map((r) => r.day))];
  // What a truck brings stands at the dock from the moment it backs in, and is then put away: one pallet for the delivery.
  for (const day of receiptDays) {
    const item = report.received.find((r) => r.day === day)!.itemId;
    const arrive = dayToMs(day) + RECEIPT_HOUR * HOUR_MS;
    trips.push({
      key: `load:${day}`,
      prop: layout.props.includes(item) ? item : "frame",
      from: dock,
      to: stock,
      pick: arrive + UNLOAD_AFTER,
      appear: arrive,
      rests: true
    });
  }

  // The forklift stops short of a load, on the walkway side of it, so the load is at the tip of its forks.
  const side = (p: Point) => (p[1] >= layout.aisle ? 1 : -1);
  const stand = (p: Point): Point => [p[0], p[1] - side(p) * Math.min(FORK_REACH, Math.abs(p[1] - layout.aisle))];
  const facing = (p: Point) => (side(p) * Math.PI) / 2;
  let forklift = { at: FORKLIFT_PARK, heading: Math.PI / 2, lift: 0 };
  for (const trip of forkliftTrips(trips)) {
    const down = trip.pick + TRAVEL;
    const visible = actors.find((actor) => actor.key === trip.key);
    // Before it is fetched, and after it is set down, the load stands on the floor.
    if (!visible && trip.appear !== undefined && t >= trip.appear && t < trip.pick)
      actors.push({ key: trip.key, prop: trip.prop, x: trip.from[0], y: trip.from[1], alpha: Math.min(1, ((t - trip.appear) / SET_DOWN_REST) * 4) });
    if (!visible && trip.rests && t >= down && t < down + SET_DOWN_REST)
      actors.push({ key: trip.key, prop: trip.prop, x: trip.to[0], y: trip.to[1], alpha: Math.min(1, (1 - (t - down) / SET_DOWN_REST) * 4) });
    if (t < trip.pick - FORK_LEAD || t >= down + FORK_LEAD) continue;

    if (t < trip.pick) {
      const drive = pose(route(FORKLIFT_PARK, stand(trip.from)), (t - (trip.pick - FORK_LEAD)) / FORK_LEAD);
      forklift = { at: drive.at, heading: drive.heading, lift: 0 };
    } else if (t < down) {
      const lifting = t < trip.pick + FORK_LIFT_TIME;
      const lowering = t >= down - FORK_LIFT_TIME;
      if (lifting) forklift = { at: stand(trip.from), heading: facing(trip.from), lift: ease((t - trip.pick) / FORK_LIFT_TIME) };
      else if (lowering) forklift = { at: stand(trip.to), heading: facing(trip.to), lift: ease((down - t) / FORK_LIFT_TIME) };
      else {
        const drive = pose(route(stand(trip.from), stand(trip.to)), (t - trip.pick - FORK_LIFT_TIME) / (TRAVEL - 2 * FORK_LIFT_TIME));
        // It backs away from where the load stood, then drives forward.
        forklift = { at: drive.at, heading: drive.leg === 0 ? facing(trip.from) : drive.heading, lift: 1 };
      }
      const held: Point = [forklift.at[0] + Math.cos(forklift.heading) * FORK_REACH, forklift.at[1] + Math.sin(forklift.heading) * FORK_REACH];
      const riding = actors.find((actor) => actor.key === trip.key);
      if (riding) Object.assign(riding, { x: held[0], y: held[1], alpha: 1, carried: true, queue: undefined, rank: undefined, wait: undefined });
      else actors.push({ key: trip.key, prop: trip.prop, x: held[0], y: held[1], alpha: 1, carried: true });
    } else {
      const drive = pose(route(stand(trip.to), FORKLIFT_PARK), (t - down) / FORK_LEAD);
      // It backs away from the load it set down before it turns for home.
      forklift = { at: drive.at, heading: drive.leg === 0 ? facing(trip.to) : drive.heading, lift: 0 };
    }
  }

  const truck = (
    key: string,
    from: Point,
    to: Point,
    arrive: number,
    leave: number
  ) => {
    const drive = 2.5 * HOUR_MS;
    if (t < arrive - drive || t > leave + drive) return;
    const at =
      t < arrive
        ? lerp(from, to, (t - (arrive - drive)) / drive)
        : t > leave
          ? lerp(to, from, (t - leave) / drive)
          : to;
    // It drives in nose first and backs out the way it came.
    const heading = Math.atan2(to[1] - from[1], to[0] - from[0]);
    actors.push({ key, prop: "truck", x: at[0], y: at[1], alpha: 1, heading });
  };
  for (const day of receiptDays) {
    const arrive = dayToMs(day) + RECEIPT_HOUR * HOUR_MS;
    truck(`in:${day}`, layout.spots.dock_gate ?? dock, dock, arrive, arrive + 2 * HOUR_MS);
  }
  const shipDays = [...new Set(report.shipped.map((s) => s.day))];
  for (const day of shipDays) {
    const arrive = dayToMs(day) + SHIP_HOUR * HOUR_MS;
    truck(`out:${day}`, layout.spots.ship_gate ?? ship, ship, arrive, arrive + 1.5 * HOUR_MS);
  }

  const hour = (((t % DAY_MS) + DAY_MS) % DAY_MS) / HOUR_MS;
  return { stations, crew, actors, forklift: { x: forklift.at[0], y: forklift.at[1], heading: forklift.heading, lift: forklift.lift }, night: nightAt(t), hour };
}
