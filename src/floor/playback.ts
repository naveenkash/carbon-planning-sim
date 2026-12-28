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
  /** True for a cart that is done at the station it queues at: it never stands at the station itself. */
  parked?: boolean;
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
  /** Who they are, by name, in the order the crew plan lists them. */
  who: Record<string, string[]>;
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
export const FORKLIFT_PARK: Point = [-9.3, -1.1];
/** How tight a truck turns, in metres. */
const TURN_RADIUS = 3.6;
/**
 * Each road has a turning bay on one side, by its door (TURNING_BAYS in art/workshop/floor_plan.py). A truck starts
 * its turn this far from where it will stand, so that the swing goes into the bay and nowhere else.
 */
const DOCK_TURN = { side: 1, back: 9.4 } as const;
const SHIP_TURN = { side: 1, back: 12.5 } as const;

/**
 * A truck's way in, at share `u` of the drive: forward up the road, a quarter turn out to one side,
 * a quarter turn backing in behind it, then straight back to the door. It ends with its doors at the
 * building and its nose to the road, as a delivery truck stands at a dock.
 */
export function truckIn(
  from: Point,
  to: Point,
  u: number,
  side: 1 | -1 = 1,
  turnBack = 12
): { at: Point; heading: number } {
  const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
  const inward = Math.atan2(to[1] - from[1], to[0] - from[0]);
  if (length < 1e-6) return { at: to, heading: inward + Math.PI };
  const dir: Point = [(to[0] - from[0]) / length, (to[1] - from[1]) / length];
  const out: Point = [-dir[1] * side, dir[0] * side];
  const back = Math.min(turnBack, length * 0.5);
  const radius = Math.min(TURN_RADIUS, back / 2.5);
  const arc = (Math.PI / 2) * radius;
  // Backing takes twice as long a metre as driving forward.
  const legs = [length - back, arc, 2 * arc, 2 * (back - 2 * radius)];
  const total = legs.reduce((sum, leg) => sum + leg, 0);
  let left = Math.min(1, Math.max(0, u)) * total;
  const turnAt: Point = [to[0] - dir[0] * back, to[1] - dir[1] * back];
  const alongLane = (base: Point, a: number, b: number): Point => [
    base[0] + dir[0] * a + out[0] * b,
    base[1] + dir[1] * a + out[1] * b
  ];
  if (left <= legs[0]!) return { at: alongLane(from, left, 0), heading: inward };
  left -= legs[0]!;
  if (left <= legs[1]!) {
    // Forward, swinging out to the side.
    const turned = (left / legs[1]!) * (Math.PI / 2);
    return {
      at: alongLane(turnAt, Math.sin(turned) * radius, (1 - Math.cos(turned)) * radius),
      heading: inward + side * turned
    };
  }
  left -= legs[1]!;
  if (left <= legs[2]!) {
    // Backing, swinging its tail in behind it towards the door.
    const turned = (left / legs[2]!) * (Math.PI / 2);
    return {
      at: alongLane(turnAt, radius + (1 - Math.cos(turned)) * radius, (1 - Math.sin(turned)) * radius),
      heading: inward + side * (Math.PI / 2 + turned)
    };
  }
  left -= legs[2]!;
  const share = legs[3]! > 0 ? left / legs[3]! : 1;
  return { at: alongLane(turnAt, 2 * radius + share * (back - 2 * radius), 0), heading: inward + Math.PI };
}

/** A truck is unloaded this long after it backs in. */
const UNLOAD_AFTER = 0.25 * HOUR_MS;

/** Game time the forks take to raise a load, and to set it down. */
const FORK_LIFT_TIME = 0.5 * HOUR_MS;
/** Game time a load stands where it was set down before it is put on the shelf. */
const SET_DOWN_REST = 0.75 * HOUR_MS;
/** Game time between two loads set out from the shelves. */
const SET_OUT_GAP = 0.75 * HOUR_MS;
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
  const hour = (((t % DAY_MS) + DAY_MS) % DAY_MS) / HOUR_MS;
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
    // Place 0 is the station itself. A cart that is done there waits clear of it, from the first waiting spot on.
    let place = 0;
    for (const actor of line) {
      if (actor.parked && place === 0) place = 1;
      actor.wait = place++;
    }
  }
  return actors;
}

/**
 * The floor at instant `t` (epoch ms) of the week in `report`.
 */
export function frameAt(report: WeekReport, layout: Layout, t: number): Frame {
  const stations: Record<string, StationState> = {};
  const crew: Record<string, number> = {};
  const who: Record<string, string[]> = {};
  for (const id of Object.keys(layout.stations)) {
    const open = (report.openHours[id] ?? []).some((w) => t >= w.start && t < w.end);
    const busy = report.slots.some((s) => s.stationId === id && t >= s.start && t < s.end);
    const down = report.down?.stationId === id && t < report.down.until;
    stations[id] = down ? "down" : open && busy ? "running" : "idle";
    // People are at their station while it is open, and go home when it shuts.
    who[id] = open ? (report.crew[id]?.[Math.floor((t - report.start) / DAY_MS)] ?? []) : [];
    crew[id] = who[id]!.length;
  }

  const actors: Actor[] = [];
  const stock = layout.spots.stock ?? [0, 0];
  // What comes off the shelves is set out beside where finished work is set down, so the two never share a spot.
  const setOut = layout.spots.stock_out ?? stock;

  // A cart goes down to the walkway, along it, and up to where it is going.
  const route = (a: Point, b: Point): Point[] => [a, [a[0], layout.aisle], [b[0], layout.aisle], b];

  const trips: Trip[] = [];
  const byJob = new Map<string, WeekReport["slots"]>();
  for (const slot of report.slots) {
    if (!layout.stations[slot.stationId]) continue;
    byJob.set(slot.jobId, [...(byJob.get(slot.jobId) ?? []), slot]);
  }
  for (const slots of byJob.values()) slots.sort((a, b) => a.start - b.start);
  // Jobs that start together are set out one after another: each leaves the shelves `SET_OUT_GAP` before
  // the one after it, so two carts are never on the same stretch of floor, and waits at its station.
  const leaves = new Map<string, number>();
  let next = Infinity;
  for (const [jobId, slots] of [...byJob].sort((a, b) => b[1][0]!.start - a[1][0]!.start || (a[0] < b[0] ? 1 : -1))) {
    if (slots[0]!.start <= report.start) continue;
    next = Math.min(slots[0]!.start - TRAVEL, next - SET_OUT_GAP);
    leaves.set(jobId, next);
  }
  const dock = layout.spots.dock ?? [0, 0];
  // What a truck brings is set down behind it, inside the door.
  const dockLoad = layout.spots.dock_load ?? dock;
  const ship = layout.spots.ship ?? [0, 0];
  const receiptDays = [...new Set(report.received.map((r) => r.day))];
  const unloadAt = (day: string) => dayToMs(day) + RECEIPT_HOUR * HOUR_MS + UNLOAD_AFTER;

  // There are two spots by the shelves. Each load that goes on or comes off them has one to itself for as
  // long as it is there: its usual one, or the other when that is taken.
  const uses: { id: string; from: number; until: number; prefer: Point[] }[] = [];
  for (const [jobId, slots] of byJob) {
    const end = slots[slots.length - 1]!;
    if (end.finished && report.completed.some((c) => c.jobId === jobId))
      uses.push({
        id: `away:${jobId}`,
        from: end.end + TRAVEL / 2,
        until: end.end + TRAVEL + SET_DOWN_REST,
        prefer: [stock, setOut]
      });
    const leave = leaves.get(jobId);
    if (leave !== undefined)
      uses.push({
        id: `out:${jobId}`,
        from: leave - SET_DOWN_REST,
        until: leave + FORK_LIFT_TIME,
        prefer: [setOut, stock]
      });
  }
  for (const day of receiptDays)
    uses.push({
      id: `load:${day}`,
      from: unloadAt(day) + TRAVEL / 2,
      until: unloadAt(day) + TRAVEL + SET_DOWN_REST,
      prefer: [stock, setOut]
    });
  const shelf = new Map<string, Point>();
  const taken: { spot: Point; until: number }[] = [];
  for (const use of uses.sort((a, b) => a.from - b.from || (a.id < b.id ? -1 : 1))) {
    const spot =
      use.prefer.find((p) => !taken.some((other) => other.spot === p && other.until > use.from)) ?? use.prefer[0]!;
    taken.push({ spot, until: use.until });
    shelf.set(use.id, spot);
  }

  for (const [jobId, slots] of byJob) {
    // One visit to a station, however many shifts its step is spread over.
    const visits: Visit[] = [];
    for (const slot of slots) {
      const last = visits[visits.length - 1];
      if (last && last.stationId === slot.stationId) {
        last.slots.push(slot);
        last.end = slot.end;
        last.finished = slot.finished;
      } else
        visits.push({
          stationId: slot.stationId,
          start: slot.start,
          end: slot.end,
          finished: slot.finished,
          slots: [slot]
        });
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
    const leave = leaves.get(jobId) ?? first.start - TRAVEL;
    const putAwayAt = shelf.get(`away:${jobId}`) ?? stock;
    const setOutAt = shelf.get(`out:${jobId}`) ?? setOut;
    // Finished work is carried to the shelf, and what a new job is made on is carried out from it.
    if (done && last.finished)
      trips.push({
        key: `job:${jobId}`,
        prop,
        from: layout.stations[last.stationId]!.out,
        to: putAwayAt,
        pick: last.end,
        rests: true
      });
    if (first.start > report.start)
      trips.push({
        key: `job:${jobId}`,
        prop,
        from: setOutAt,
        to: layout.stations[first.stationId]!.in,
        pick: leave,
        appear: leave - SET_DOWN_REST,
        rests: false
      });
    let at: Point | null = null;
    let alpha = 1;
    let queue: string | undefined;
    let rank: number | undefined;
    let parked = false;
    // A job that began in an earlier week is already waiting at its station.
    const carried = first.start <= report.start;
    if (t < first.start) {
      const k = (t - leave) / TRAVEL;
      if (carried) {
        // So is every other job carried over to this station: each takes its own place in the line.
        at = layout.stations[first.stationId]!.in;
        [queue, rank] = [first.stationId, first.start];
      } else if (k >= 1) {
        // Set out ahead of another job, it is at its station early and waits there for the step to start.
        at = layout.stations[first.stationId]!.in;
        [queue, rank] = [first.stationId, first.start];
      } else if (k >= 0) {
        at = along(route(setOutAt, layout.stations[first.stationId]!.in), k);
        // Full size for the trip: it grows in the first moment, where a shrunken cart would be a dot on the floor.
        alpha = Math.min(1, k * 14);
      }
    } else if (t >= last.end) {
      if (done && last.finished) {
        const k = (t - last.end) / TRAVEL;
        if (k < 1) {
          at = along(route(layout.stations[last.stationId]!.out, putAwayAt), k);
          alpha = Math.min(1, (1 - k) * 14);
        }
      } else {
        at = within(last, t);
        // Done here but not finished as a job, it stays by this station until next week sends it on.
        // It stands in the station's line, behind the work still to do there, so two such carts never share a place.
        [queue, rank] = [last.stationId, last.finished ? Number.MAX_SAFE_INTEGER / 2 + last.end / 1000 : last.start];
        parked = last.finished;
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
          // It comes to the station's way in, up the same line every time, whatever is being worked there.
          const to = layout.stations[visit.stationId]!.in;
          const k = (t - before.end) / travel;
          at = along(route(from, to), k);
          // On the last stretch, in from the walkway, it joins that station's line: if another job is
          // at the way in, it turns off to a waiting spot and does not drive into it.
          if (k > 0.5 && Math.abs(at[0] - to[0]) < 1e-9) [queue, rank] = [visit.stationId, visit.start];
        } else {
          at = within(visit, t);
          [queue, rank] = [visit.stationId, t >= visit.start ? -1 : visit.start];
        }
        break;
      }
    }
    if (at)
      actors.push({ key: `job:${jobId}`, prop, x: at[0], y: at[1], alpha, queue, rank, ...(parked ? { parked } : {}) });
  }
  lineUp(actors);

  // What a truck brings stands at the dock from the moment it backs in, and is then put away: one pallet for the delivery.
  for (const day of receiptDays) {
    const item = report.received.find((r) => r.day === day)!.itemId;
    trips.push({
      key: `load:${day}`,
      prop: layout.props.includes(item) ? item : "frame",
      from: dockLoad,
      to: shelf.get(`load:${day}`) ?? stock,
      pick: unloadAt(day),
      appear: unloadAt(day) - UNLOAD_AFTER,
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
      actors.push({
        key: trip.key,
        prop: trip.prop,
        x: trip.from[0],
        y: trip.from[1],
        alpha: Math.min(1, ((t - trip.appear) / SET_DOWN_REST) * 4)
      });
    if (!visible && trip.rests && t >= down && t < down + SET_DOWN_REST)
      actors.push({
        key: trip.key,
        prop: trip.prop,
        x: trip.to[0],
        y: trip.to[1],
        alpha: Math.min(1, (1 - (t - down) / SET_DOWN_REST) * 4)
      });
    if (t < trip.pick - FORK_LEAD || t >= down + FORK_LEAD) continue;

    if (t < trip.pick) {
      const drive = pose(route(FORKLIFT_PARK, stand(trip.from)), (t - (trip.pick - FORK_LEAD)) / FORK_LEAD);
      forklift = { at: drive.at, heading: drive.heading, lift: 0 };
    } else if (t < down) {
      const lifting = t < trip.pick + FORK_LIFT_TIME;
      const lowering = t >= down - FORK_LIFT_TIME;
      if (lifting)
        forklift = { at: stand(trip.from), heading: facing(trip.from), lift: ease((t - trip.pick) / FORK_LIFT_TIME) };
      else if (lowering)
        forklift = { at: stand(trip.to), heading: facing(trip.to), lift: ease((down - t) / FORK_LIFT_TIME) };
      else {
        const drive = pose(
          route(stand(trip.from), stand(trip.to)),
          (t - trip.pick - FORK_LIFT_TIME) / (TRAVEL - 2 * FORK_LIFT_TIME)
        );
        // It backs away from where the load stood, then drives forward.
        forklift = { at: drive.at, heading: drive.leg === 0 ? facing(trip.from) : drive.heading, lift: 1 };
      }
      const held: Point = [
        forklift.at[0] + Math.cos(forklift.heading) * FORK_REACH,
        forklift.at[1] + Math.sin(forklift.heading) * FORK_REACH
      ];
      const riding = actors.find((actor) => actor.key === trip.key);
      if (riding)
        Object.assign(riding, {
          x: held[0],
          y: held[1],
          alpha: 1,
          carried: true,
          queue: undefined,
          rank: undefined,
          wait: undefined
        });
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
    leave: number,
    /** The side it swings out to when it turns round: 1 is to its left as it drives in. */
    turn: { side: 1 | -1; back: number }
  ) => {
    const drive = 2.5 * HOUR_MS;
    if (t < arrive - drive || t > leave + drive) return;
    // It drives in nose first, turns round in the yard, backs up to the door, and drives out nose first.
    const { at, heading } =
      t < arrive
        ? truckIn(from, to, (t - (arrive - drive)) / drive, turn.side, turn.back)
        : {
            at: t > leave ? lerp(to, from, (t - leave) / drive) : to,
            heading: Math.atan2(from[1] - to[1], from[0] - to[0])
          };
    actors.push({ key, prop: "truck", x: at[0], y: at[1], alpha: 1, heading });
  };
  for (const day of receiptDays) {
    const arrive = dayToMs(day) + RECEIPT_HOUR * HOUR_MS;
    truck(`in:${day}`, layout.spots.dock_gate ?? dock, dock, arrive, arrive + 2 * HOUR_MS, DOCK_TURN);
  }
  const shipDays = [...new Set(report.shipped.map((s) => s.day))];
  for (const day of shipDays) {
    const arrive = dayToMs(day) + SHIP_HOUR * HOUR_MS;
    truck(`out:${day}`, layout.spots.ship_gate ?? ship, ship, arrive, arrive + 1.5 * HOUR_MS, SHIP_TURN);
  }

  const hour = (((t % DAY_MS) + DAY_MS) % DAY_MS) / HOUR_MS;
  return {
    stations,
    crew,
    who,
    actors,
    forklift: { x: forklift.at[0], y: forklift.at[1], heading: forklift.heading, lift: forklift.lift },
    night: nightAt(t),
    hour
  };
}
