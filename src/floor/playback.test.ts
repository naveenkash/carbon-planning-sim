// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { DAY_MS, dayToMs, HOUR_MS } from "../game/dates.ts";
import type { WeekReport } from "../game/types.ts";
import { truckIn, FORKLIFT_PARK, frameAt, type Layout, watchSpans, forkliftTrips } from "./playback.ts";

const layout: Layout = {
  stations: {
    saw: { at: [100, 100], in: [80, 100], out: [120, 100], work: [100, 90, 1] },
    welder: { at: [300, 100], in: [280, 100], out: [320, 100], work: [300, 90, 1] }
  },
  spots: { stock: [0, 0], dock: [0, 300], dock_gate: [-100, 300], ship: [500, 300], ship_gate: [500, 400] },
  aisle: 50,
  props: ["frame", "truck"]
};

const start = dayToMs("2027-01-04");
const at = (day: number, hour: number) => start + day * DAY_MS + hour * HOUR_MS;
const week = () => [0, 1, 2, 3, 4].map((d) => ({ start: at(d, 8), end: at(d, 16) }));

const report = (over: Partial<WeekReport> = {}): WeekReport => ({
  week: 0,
  startDay: "2027-01-04",
  start,
  end: start + 7 * DAY_MS,
  slots: [],
  openHours: { saw: week(), welder: week() },
  crew: {},
  workUntil: {},
  down: null,
  received: [],
  completed: [],
  waiting: [],
  shipped: [],
  cancelled: [],
  calls: [],
  charges: [],
  cashBefore: 0,
  cashAfter: 0,
  goodwillBefore: 50,
  goodwillAfter: 50,
  headline: "",
  ...over
});

const slot = (stationId: string, from: number, to: number, finished = true) => ({
  operationId: `J-1:${stationId}`,
  jobId: "J-1",
  itemId: "frame",
  name: stationId,
  stationId,
  start: from,
  end: to,
  finished,
  operators: [] as string[]
});

describe("frameAt", () => {
  it("runs a station only while it is open and has work", () => {
    const r = report({ slots: [slot("saw", at(0, 8), at(1, 10))] });
    expect(frameAt(r, layout, at(0, 9)).stations.saw).toBe("running");
    // the operation spans the night, but nobody is there
    expect(frameAt(r, layout, at(0, 20)).stations.saw).toBe("idle");
    expect(frameAt(r, layout, at(1, 9)).stations.saw).toBe("running");
    expect(frameAt(r, layout, at(1, 10)).stations.saw).toBe("idle");
    expect(frameAt(r, layout, at(0, 9)).stations.welder).toBe("idle");
  });

  it("shows a broken station as down until the instant it is back", () => {
    const r = report({ down: { stationId: "saw", until: at(2, 0) } });
    expect(frameAt(r, layout, at(1, 23)).stations.saw).toBe("down");
    expect(frameAt(r, layout, at(2, 0)).stations.saw).toBe("idle");
    expect(frameAt(r, layout, at(1, 9)).stations.welder).toBe("idle");
  });

  it("moves a job's cart from stock to each station and back when it is complete", () => {
    const r = report({
      slots: [slot("saw", at(0, 8), at(0, 12)), slot("welder", at(1, 8), at(1, 12))],
      completed: [{ jobId: "J-1", itemId: "frame", quantity: 1, day: "2027-01-05", at: at(1, 12) }]
    });
    const cart = (t: number) => frameAt(r, layout, t).actors.find((a) => a.key === "job:J-1");
    expect(cart(at(0, 2))).toBeUndefined();
    // it is at the way in when its step starts, and crosses to the way out as the step is worked
    expect(cart(at(0, 8))).toMatchObject({ x: 80, y: 100 });
    expect(cart(at(0, 10))).toMatchObject({ x: 100, y: 100 });
    // it leaves as soon as the saw is done with it, and waits at the welder until its work starts
    expect(cart(at(0, 15))).toMatchObject({ x: 280, y: 100 });
    expect(cart(at(1, 8))).toMatchObject({ x: 280, y: 100 });
    const leaving = cart(at(1, 13))!;
    expect(leaving.x).toBeLessThan(320);
    expect(leaving.x).toBeGreaterThan(0);
    expect(cart(at(1, 18))).toBeUndefined();
  });

  it("takes a cart along the walkway, not straight through the machines", () => {
    const r = report({ slots: [slot("saw", at(0, 8), at(0, 12)), slot("welder", at(1, 8), at(1, 12))] });
    const cart = (t: number) => frameAt(r, layout, t).actors.find((a) => a.key === "job:J-1")!;
    // half way from the saw's exit to the welder's entry it is on the walkway
    expect(cart(at(0, 13.25))).toMatchObject({ x: 200, y: 50 });
    // and it never leaves the legs of that path
    for (let hour = 12; hour <= 14.5; hour += 0.125) {
      const { x, y } = cart(at(0, hour));
      expect(x === 120 || x === 280 || y === 50).toBe(true);
    }
  });

  it("keeps a cart full size while it travels, so it never crosses the floor as a speck", () => {
    const r = report({
      slots: [slot("saw", at(0, 8), at(0, 12))],
      completed: [{ jobId: "J-1", itemId: "frame", quantity: 1, day: "2027-01-04", at: at(0, 12) }]
    });
    const cart = (t: number) => frameAt(r, layout, t).actors.find((a) => a.key === "job:J-1");
    // on its way in and on its way out, a tenth of the trip from either end
    for (const hour of [5.75, 7, 7.75, 12.25, 13, 14.25]) expect(cart(at(0, hour))!.alpha, `${hour} h`).toBe(1);
    // set down at stock, it stands there a moment at full size, and is then put away
    expect(cart(at(0, 14.6))).toMatchObject({ x: 0, y: 0, alpha: 1 });
    expect(cart(at(0, 14.6))!.carried).toBeUndefined();
    expect(cart(at(0, 15.4))).toBeUndefined();
  });

  it("never jumps: a cart moves a little at a time, whatever the gaps between its steps", () => {
    const cases: WeekReport["slots"][] = [
      // a gap of a night between two stations
      [slot("saw", at(0, 8), at(0, 12)), slot("welder", at(1, 8), at(1, 12))],
      // handed straight on, with no gap at all
      [slot("saw", at(0, 8), at(0, 12)), slot("welder", at(0, 12), at(0, 16))],
      // one step spread over two shifts, then a short step right after it
      [slot("saw", at(0, 14), at(0, 16)), slot("saw", at(1, 8), at(1, 9)), slot("welder", at(1, 9), at(1, 11))],
      // there and back again
      [slot("saw", at(0, 8), at(0, 9)), slot("welder", at(0, 9.5), at(0, 11)), slot("saw", at(0, 11), at(0, 16))]
    ];
    for (const slots of cases) {
      const r = report({
        slots,
        completed: [{ jobId: "J-1", itemId: "frame", quantity: 1, day: "2027-01-05", at: slots.at(-1)!.end }]
      });
      let before: { x: number; y: number } | undefined;
      for (let t = start; t < start + 3 * DAY_MS; t += 3 * 60_000) {
        const cart = frameAt(r, layout, t).actors.find((a) => a.key === "job:J-1");
        // It comes from and goes back to stock, where it fades in and out.
        if (cart && before)
          expect(
            Math.hypot(cart.x - before.x, cart.y - before.y),
            `${slots.length} steps at ${(t - start) / HOUR_MS} h`
          ).toBeLessThan(40);
        if (cart && !before) expect(Math.hypot(cart.x, cart.y)).toBeLessThan(40);
        before = cart;
      }
    }
  });

  it("lines carts up at a station: the one being worked on, then the others in the order they start", () => {
    const job = (id: string, stationId: string, from: number, to: number) => ({
      ...slot(stationId, from, to),
      jobId: id,
      operationId: `${id}:${stationId}`
    });
    // B and C were welded first, so they reach the saw early and wait there. C starts last but is listed first.
    const r = report({
      slots: [
        job("C", "welder", at(0, 8), at(0, 9)),
        job("C", "saw", at(1, 8), at(1, 12)),
        job("A", "saw", at(0, 8), at(0, 12)),
        job("B", "welder", at(0, 8), at(0, 9)),
        job("B", "saw", at(0, 12), at(0, 16))
      ]
    });
    const waits = (t: number) => Object.fromEntries(frameAt(r, layout, t).actors.map((a) => [a.key, a.wait]));
    // on its way between stations a cart is in no line
    expect(waits(at(0, 10))).toEqual({ "job:A": 0, "job:B": undefined, "job:C": undefined });
    expect(waits(at(0, 11.9))).toEqual({ "job:A": 0, "job:B": 1, "job:C": 2 });
    // A is done here with more to do next week: it parks at the back of the line, clear of the way out
    // that B and C come to. The others move up.
    expect(waits(at(0, 13))).toEqual({ "job:A": 2, "job:B": 0, "job:C": 1 });
  });

  it("gives two carts that are done at one station, and two carried over to one, places of their own", () => {
    const job = (id: string, stationId: string, from: number, to: number) => ({
      ...slot(stationId, from, to),
      jobId: id,
      operationId: `${id}:${stationId}`
    });
    // A and B are both cut on Monday and have nothing more this week
    const done = report({ slots: [job("A", "saw", at(0, 8), at(0, 10)), job("B", "saw", at(0, 10), at(0, 12))] });
    const parked = frameAt(done, layout, at(3, 9)).actors;
    expect(parked.map((actor) => actor.queue)).toEqual(["saw", "saw"]);
    // neither stands at the station itself: the lane stays free for the next job
    expect(parked.map((actor) => actor.wait).sort()).toEqual([1, 2]);
    // C and D both began in an earlier week and both wait for the welder
    const carried = report({ slots: [job("C", "welder", start, at(0, 12)), job("D", "welder", start, at(0, 12))] });
    const early = report({
      slots: [
        { ...job("C", "welder", at(0, 12), at(0, 14)), start: start - 1 },
        { ...job("D", "welder", at(0, 14), at(0, 16)), start: start - 1 }
      ]
    });
    for (const r of [carried, early]) {
      const waiting = frameAt(r, layout, start).actors;
      expect(new Set(waiting.map((actor) => actor.wait)).size, "each has its own place").toBe(waiting.length);
    }
  });

  it("keeps an unfinished job at its station when the week ends", () => {
    const r = report({ slots: [slot("saw", at(4, 8), start + 7 * DAY_MS, false)] });
    expect(frameAt(r, layout, start + 7 * DAY_MS).actors[0]).toMatchObject({ x: 80, y: 100 });
  });

  it("shows a carried job at its station from the first instant", () => {
    const r = report({ slots: [slot("saw", start, at(0, 12))] });
    expect(frameAt(r, layout, start).actors[0]).toMatchObject({ x: 80, y: 100 });
  });

  it("brings one truck for a day's receipts and one for its shipments", () => {
    const r = report({
      received: [
        { poId: "PO-1", itemId: "wheel", quantity: 8, day: "2027-01-06" },
        { poId: "PO-2", itemId: "tube", quantity: 12, day: "2027-01-06" }
      ],
      shipped: [
        { orderId: "SO-1", customer: "A", itemId: "city-bike", quantity: 1, day: "2027-01-07", lateDays: 2, paid: 500 }
      ]
    });
    const unloading = frameAt(r, layout, at(2, 11));
    const trucks = unloading.actors.filter((actor) => actor.prop === "truck");
    expect(trucks).toHaveLength(1);
    // backed up to the dock: its doors at the building, its nose to the road it came by
    expect(trucks[0]).toMatchObject({ prop: "truck", x: 0, y: 300, heading: Math.PI });
    // one pallet for the whole delivery, on the forklift, which is where the pallet is
    const loads = unloading.actors.filter((actor) => actor.carried);
    expect(loads).toMatchObject([{ key: "load:2027-01-06", carried: true }]);
    // the pallet is at the tip of the forks, not in the middle of the forklift
    const fork = unloading.forklift!;
    expect(Math.hypot(loads[0]!.x - fork.x, loads[0]!.y - fork.y)).toBeCloseTo(1.45, 5);
    expect(frameAt(r, layout, at(1, 11)).actors).toEqual([]);
    // with nothing to move it stays parked, at any hour
    expect(frameAt(r, layout, at(1, 11)).forklift).toMatchObject({ x: FORKLIFT_PARK[0], y: FORKLIFT_PARK[1], lift: 0 });
    // and it is on its way to the dock before the pallet is ready
    expect(frameAt(r, layout, at(2, 10)).forklift).not.toMatchObject({ x: FORKLIFT_PARK[0], y: FORKLIFT_PARK[1] });
    expect(frameAt(r, layout, at(2, 10)).actors.some((actor) => actor.carried)).toBe(false);
    const shipping = frameAt(r, layout, at(3, 13.5));
    expect(shipping.actors).toMatchObject([{ prop: "truck", x: 500, y: 300, heading: Math.PI / 2 }]);
    // it drives out nose first: it faces the way it goes
    const leaving = frameAt(r, layout, at(3, 15)).actors[0]!;
    expect(leaving.heading).toBe(Math.PI / 2);
    expect(leaving.y).toBeGreaterThan(300);
  });

  it("is dark at night and light in the day", () => {
    const r = report();
    expect(frameAt(r, layout, at(0, 12)).night).toBe(0);
    expect(frameAt(r, layout, at(0, 0)).night).toBe(1);
    expect(frameAt(r, layout, at(0, 19.5)).night).toBeCloseTo(0.5, 6);
    expect(frameAt(r, layout, at(3, 19.5)).hour).toBeCloseTo(19.5, 6);
    expect(frameAt(r, layout, at(0, 0)).hour).toBe(0);
  });

  it("ignores a slot on a station the art does not have", () => {
    const r = report({ slots: [slot("laser", at(0, 8), at(0, 12))] });
    expect(frameAt(r, layout, at(0, 9)).actors).toEqual([]);
  });
});

describe("watchSpans", () => {
  it("covers each working day once, however many stations are open", () => {
    const spans = watchSpans(report());
    expect(spans).toHaveLength(5);
    expect(spans[0]).toEqual({ start: at(0, 5.25), end: at(0, 18.5) });
    expect(spans[4]!.end).toBe(at(4, 18.5));
  });

  it("joins an evening shift to its day and adds a Saturday", () => {
    const r = report({
      openHours: {
        saw: [...week(), { start: at(0, 16), end: at(0, 22) }, { start: at(5, 8), end: at(5, 16) }],
        welder: week()
      }
    });
    const spans = watchSpans(r);
    expect(spans).toHaveLength(6);
    expect(spans[0]).toEqual({ start: at(0, 5.25), end: at(1, 0.5) });
  });

  it("stays inside the week and includes a van on a day nobody works", () => {
    const r = report({
      openHours: { saw: [{ start: at(6, 20), end: at(7, 4) }], welder: [] },
      received: [{ poId: "PO-1", itemId: "wheel", quantity: 8, day: "2027-01-09" }]
    });
    expect(watchSpans(r)).toEqual([
      { start: at(5, 8), end: at(5, 15.5) },
      { start: at(6, 17.25), end: start + 7 * DAY_MS }
    ]);
  });

  it("is empty for a week with nothing to see", () => {
    expect(watchSpans(report({ openHours: {} }))).toEqual([]);
  });
});

describe("the people at a station", () => {
  it("stand there while it is open, and are gone at night and on a day nobody is assigned", () => {
    const r = report({ crew: { saw: [["Asha", "Bruno"], [], ["Asha"]], welder: [] } });
    expect(frameAt(r, layout, at(0, 9)).crew).toEqual({ saw: 2, welder: 0 });
    expect(frameAt(r, layout, at(0, 20)).crew.saw).toBe(0);
    expect(frameAt(r, layout, at(1, 9)).crew.saw).toBe(0);
    expect(frameAt(r, layout, at(2, 9)).crew.saw).toBe(1);
  });

  it("are named, so each one keeps their own figure on the floor", () => {
    const r = report({ crew: { saw: [["Asha", "Bruno"], [], ["Asha"]], welder: [] } });
    expect(frameAt(r, layout, at(0, 9)).who).toEqual({ saw: ["Asha", "Bruno"], welder: [] });
    expect(frameAt(r, layout, at(0, 20)).who.saw).toEqual([]);
    expect(frameAt(r, layout, at(2, 9)).who.saw).toEqual(["Asha"]);
  });
});

describe("the forklift", () => {
  it("does one trip at a time, and leaves a load that comes up while it is busy to a hand cart", () => {
    const hour = 3_600_000;
    const served = forkliftTrips([{ pick: 10 * hour }, { pick: 11 * hour }, { pick: 20 * hour }]);
    expect(served.map((trip) => trip.pick / hour)).toEqual([10, 20]);
  });

  it("takes a trip that starts the moment it is parked again", () => {
    const hour = 3_600_000;
    // 1.25 h there, 2.5 h carrying, 1.25 h back: free again 3.75 h after a pick-up, and the next needs it 1.25 h early
    expect(forkliftTrips([{ pick: 0 }, { pick: 5 * hour }]).length).toBe(2);
    expect(forkliftTrips([{ pick: 0 }, { pick: 4.99 * hour }]).length).toBe(1);
  });

  it("serves them in time order whatever order they are given in", () => {
    expect(forkliftTrips([{ pick: 9e7 }, { pick: 1e7 }]).map((trip) => trip.pick)).toEqual([1e7, 9e7]);
  });
});

describe("a load's whole trip on the forklift", () => {
  const r = report({ received: [{ poId: "PO-1", itemId: "wheel", quantity: 8, day: "2027-01-06" }] });
  // the truck backs in at 10:30; the pallet is lifted at 10:45 and is down 2.5 hours later, at 13:15
  const pallet = (hour: number) =>
    frameAt(r, layout, at(2, hour)).actors.find((actor) => actor.key === "load:2027-01-06");
  const fork = (hour: number) => frameAt(r, layout, at(2, hour)).forklift!;

  it("stands on the dock from the moment the truck is in, before anything lifts it", () => {
    expect(pallet(10.4)).toBeUndefined();
    const waiting = pallet(10.6)!;
    expect(waiting.carried).toBeUndefined();
    expect([waiting.x, waiting.y]).toEqual(layout.spots.dock);
  });

  it("is lifted where it stands: the forks rise before the forklift moves off", () => {
    const began = fork(10.75);
    const mid = fork(11);
    expect(began.lift).toBe(0);
    expect(mid.lift).toBeGreaterThan(0);
    expect(mid.lift).toBeLessThan(1);
    expect([mid.x, mid.y]).toEqual([began.x, began.y]);
    const lifted = pallet(11)!;
    expect(lifted.carried).toBe(true);
    expect(lifted.x).toBeCloseTo(layout.spots.dock![0], 5);
    expect(lifted.y).toBeCloseTo(layout.spots.dock![1], 5);
  });

  it("rides with the forks up, and backs away from the dock without turning round", () => {
    const backing = fork(11.3);
    expect(backing.lift).toBe(1);
    expect(backing.heading).toBe(fork(11).heading);
  });

  it("is set down where it is going, forks lowering to the floor, then stands there before it is put away", () => {
    const lowering = fork(13);
    expect(lowering.lift).toBeGreaterThan(0);
    expect(lowering.lift).toBeLessThan(1);
    const down = pallet(13.3)!;
    expect(down.carried).toBeUndefined();
    expect([down.x, down.y]).toEqual(layout.spots.stock);
    expect(fork(13.3).lift).toBe(0);
    expect(pallet(14.1)).toBeUndefined();
  });

  it("never jumps: from the dock to the shelf it moves a little at a time", () => {
    let before = pallet(10.6)!;
    for (let hour = 10.62; hour < 13.9; hour += 0.02) {
      const now = pallet(hour)!;
      expect(Math.hypot(now.x - before.x, now.y - before.y), `at ${hour.toFixed(2)}`).toBeLessThan(40);
      before = now;
    }
  });

  it("is still when the clock is: the same instant always gives the same forklift", () => {
    expect(fork(11.7)).toEqual(fork(11.7));
  });
});

describe("a truck's way in", () => {
  const from: [number, number] = [0, 0];
  const to: [number, number] = [40, 0];
  const steps = Array.from({ length: 401 }, (_, i) => truckIn(from, to, i / 400));

  it("starts at the gate nose first and ends at the door with its nose to the road", () => {
    expect(steps[0]).toMatchObject({ at: [0, 0], heading: 0 });
    expect(steps.at(-1)!.at[0]).toBeCloseTo(40, 6);
    expect(steps.at(-1)!.at[1]).toBeCloseTo(0, 6);
    expect(steps.at(-1)!.heading).toBeCloseTo(Math.PI, 6);
  });

  it("never jumps and never turns on the spot", () => {
    for (let i = 1; i < steps.length; i += 1) {
      const moved = Math.hypot(steps[i]!.at[0] - steps[i - 1]!.at[0], steps[i]!.at[1] - steps[i - 1]!.at[1]);
      const turned = Math.abs(steps[i]!.heading - steps[i - 1]!.heading);
      expect(moved).toBeLessThan(0.2);
      expect(turned).toBeLessThan(0.05);
      // it turns only while it moves
      if (turned > 1e-9) expect(moved).toBeGreaterThan(0);
    }
  });

  it("moves along its own length: forward on the way up, backward on the way to the door", () => {
    for (let i = 1; i < steps.length; i += 1) {
      const dx = steps[i]!.at[0] - steps[i - 1]!.at[0];
      const dy = steps[i]!.at[1] - steps[i - 1]!.at[1];
      const moved = Math.hypot(dx, dy);
      if (moved < 1e-6) continue;
      const mid = (steps[i]!.heading + steps[i - 1]!.heading) / 2;
      // sideways slip would show as a small dot product
      expect(Math.abs((dx * Math.cos(mid) + dy * Math.sin(mid)) / moved)).toBeGreaterThan(0.99);
    }
    const last = steps.at(-1)!,
      before = steps.at(-20)!;
    expect((last.at[0] - before.at[0]) * Math.cos(last.heading)).toBeLessThan(0);
  });

  it("swings out to the side it is given", () => {
    expect(Math.max(...steps.map((step) => step.at[1]))).toBeGreaterThan(3);
    expect(Math.min(...Array.from({ length: 401 }, (_, i) => truckIn(from, to, i / 400, -1).at[1]))).toBeLessThan(-3);
  });
});

describe("the two spots by the shelves", () => {
  const shelves: Layout = { ...layout, spots: { ...layout.spots, stock: [0, 0], stock_out: [-20, 0] } };
  const job = (id: string, station: string, from: number, to: number) => ({
    ...slot(station, from, to),
    jobId: id,
    operationId: `${id}:${station}`
  });
  const cart = (r: WeekReport, t: number, id: string) =>
    frameAt(r, shelves, t).actors.find((a) => a.key === `job:${id}`);

  it("set out two jobs that start together one after the other, never both on the same floor", () => {
    const r = report({ slots: [job("J-1", "saw", at(1, 8), at(1, 12)), job("J-2", "welder", at(1, 8), at(1, 12))] });
    let both = 0;
    for (let t = at(0, 20); t < at(1, 8); t += HOUR_MS / 20) {
      const a = cart(r, t, "J-1");
      const b = cart(r, t, "J-2");
      if (!a || !b) continue;
      both++;
      expect(Math.hypot(a.x - b.x, a.y - b.y), `at ${(t - at(1, 0)) / HOUR_MS} h`).toBeGreaterThan(8);
    }
    expect(both).toBeGreaterThan(0);
  });

  it("have the job that was set out first wait at its station until its step starts", () => {
    const r = report({ slots: [job("J-1", "saw", at(1, 8), at(1, 12)), job("J-2", "welder", at(1, 8), at(1, 12))] });
    const first = cart(r, at(1, 7.5), "J-1")!;
    expect([first.x, first.y]).toEqual(shelves.stations.saw!.in);
    // the other is still on its way, and is there when its step starts
    const second = cart(r, at(1, 7.5), "J-2")!;
    expect([second.x, second.y]).not.toEqual(shelves.stations.welder!.in);
    const there = cart(r, at(1, 8), "J-2")!;
    expect([there.x, there.y]).toEqual(shelves.stations.welder!.in);
  });

  it("set a job's material out away from where finished work is set down", () => {
    const r = report({ slots: [job("J-1", "saw", at(1, 8), at(1, 12))] });
    // the load stands by the shelves before the forklift lifts it
    const standing = cart(r, at(1, 5), "J-1")!;
    expect([standing.x, standing.y]).toEqual(shelves.spots.stock_out);
  });

  it("send finished work to the other spot while a delivery stands on its own", () => {
    // the truck's load is lifted at 10:45 and the job ends at 11:00, so both are bound for the shelves together
    const done = job("J-1", "saw", at(0, 8), at(0, 11));
    const r = report({
      slots: [done],
      completed: [{ jobId: "J-1", itemId: "frame", quantity: 1, day: "2027-01-04" }],
      received: [{ itemId: "frame", quantity: 1, day: "2027-01-04" }]
    } as Partial<WeekReport>);
    const load = frameAt(r, shelves, at(0, 13.4)).actors.find((a) => a.key === "load:2027-01-04")!;
    expect([load.x, load.y]).toEqual(shelves.spots.stock);
    const arriving = cart(r, at(0, 13.45), "J-1")!;
    expect(Math.hypot(arriving.x - -20, arriving.y)).toBeLessThan(1);
  });
});
