// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { busyShop } from "../game/busy-shop.ts";
import { advanceWeek, applyMove, currentPlan, newGame } from "../game/game.ts";
import type { GameState } from "../game/types.ts";
import { playRange } from "./playback.ts";
import { stationLoads, stationsAt, timeAxis, weekStory, workedShare } from "./story.ts";

/** Plays a busy week: releases everything, books overtime, rushes a job, expedites a truck. */
function busyWeek(state: GameState): GameState {
  for (let guard = 0; guard < 40; guard++) {
    const order = currentPlan(state).items.flatMap((item) => item.plannedOrders)[0];
    if (!order) break;
    const next = applyMove(state, { type: "release", plannedOrderId: order.id }).state;
    if (next === state) break;
    state = next;
  }
  state = applyMove(state, { type: "overtime", stationId: "welder", shift: "saturday" }).state;
  const job = state.scenario.jobs.find((j) => j.deadlineType !== "ASAP");
  if (job) state = applyMove(state, { type: "rush", jobId: job.id }).state;
  const po = state.scenario.purchaseOrders[0];
  if (po) state = applyMove(state, { type: "expedite", poId: po.id }).state;
  const called = state.scenario.jobs[0];
  if (called) state = applyMove(state, { type: "call", jobId: called.id, day: state.scenario.today }).state;
  return advanceWeek(state);
}

const reports = (seed: number, step: (state: GameState) => GameState) => {
  let state = busyShop(seed);
  for (let guard = 0; guard < 12 && state.phase === "planning"; guard++) state = step(state);
  return state.history;
};

describe("weekStory", () => {
  it("accounts for every cent of the week, whatever was played", () => {
    for (const seed of [1, 7, 42, 99, 2024]) {
      for (const step of [busyWeek, advanceWeek]) {
        for (const report of reports(seed, step)) {
          const told = weekStory(report).reduce((sum, beat) => sum + beat.amount, 0);
          expect(told).toBeCloseTo(report.cashAfter - report.cashBefore, 2);
        }
      }
    }
  });

  it("keeps its beats in order and inside the played range", () => {
    for (const report of reports(7, busyWeek)) {
      const { start, end } = playRange(report);
      const beats = weekStory(report);
      expect(new Set(beats.map((beat) => beat.key)).size).toBe(beats.length);
      beats.forEach((beat, i) => {
        expect(beat.at).toBeGreaterThanOrEqual(start);
        expect(beat.at).toBeLessThanOrEqual(end);
        if (i > 0) expect(beat.at).toBeGreaterThanOrEqual(beats[i - 1]!.at);
      });
    }
  });

  it("ties a paid move to the player and to the place it acts on", () => {
    const first = reports(7, busyWeek)[0]!;
    const beats = weekStory(first);
    const shift = beats.find((beat) => beat.title.startsWith("Saturday shift"))!;
    expect(shift.where).toBe("welder");
    expect(shift.at).toBe(first.start);
    expect(shift.detail).toContain("Your move");
    expect(shift.amount).toBeLessThan(0);
  });

  it("says which job a step waited for when its station was taken", () => {
    const waited = reports(7, busyWeek)
      .flatMap((report) => weekStory(report))
      .filter((beat) => beat.detail.includes("It waited for"));
    expect(waited.length).toBeGreaterThan(0);
    for (const beat of waited) expect(beat.minor).toBe(true);
  });

  it("a step's start names its job and sets its work apart from the reason", () => {
    const starts = reports(7, busyWeek)
      .flatMap((report) => weekStory(report))
      .filter((beat) => beat.title.includes("starts on"));
    expect(starts.length).toBeGreaterThan(0);
    for (const beat of starts) {
      expect(beat.title.startsWith(beat.subject!)).toBe(true);
      expect(beat.work!.step).not.toBe("");
      expect(beat.detail).not.toContain(beat.work!.step);
    }
    // A step done in one visit says how many it makes and how long that takes; a step split over visits does not.
    const whole = starts.filter((beat) => beat.work!.made);
    expect(whole.length).toBeGreaterThan(0);
    for (const beat of whole) expect(beat.work!.hours).toBeGreaterThan(0);
    // A step that runs overnight counts its open hours only: no week here has a station open past 16 hours a day.
    const week = reports(7, busyWeek)[0]!;
    for (const slot of week.slots) {
      const line = weekStory(week).find((beat) => beat.at === slot.start && beat.subject === slot.jobId);
      const days = Math.ceil((slot.end - slot.start) / 86_400_000);
      if (line?.work?.hours !== undefined) expect(line.work.hours).toBeLessThanOrEqual(days * 16);
    }
    for (const beat of starts.filter((other) => !other.work!.made)) expect(beat.work!.hours).toBeUndefined();
  });

  it("a week where nothing was released still closes its books", () => {
    const report = reports(7, advanceWeek)[0]!;
    const beats = weekStory(report);
    expect(beats.every((beat) => !beat.title.includes("starts on"))).toBe(report.slots.length === 0);
    expect(beats.length).toBeGreaterThan(0);
  });

  it("names items the way it is told to", () => {
    const report = reports(7, busyWeek).find((r) => r.received.length > 0)!;
    const truck = weekStory(report, (id) => `<${id}>`).find((beat) => beat.title.startsWith("Truck in"))!;
    expect(truck.title).toContain(`<${report.received[0]!.itemId}>`);
  });
});

describe("moves made with the clock stopped", () => {
  const week = reports(7, busyWeek)[0]!;
  const noon = week.start + 2 * 24 * 3_600_000 + 12 * 3_600_000;

  it("tells a paid move at the time it was made, and a planned one as the week opens", () => {
    const charged = {
      ...week,
      charges: [
        ...week.charges,
        { label: "Saturday shift, Welder", amount: -120 },
        { label: "Sooner delivery of PO-9", amount: -140 }
      ]
    };
    const planned = weekStory(charged);
    expect(planned.find((beat) => beat.title === "Saturday shift booked at the Welder")!.at).toBe(week.start);
    const stopped = weekStory(charged, undefined, [{ at: noon, charge: "Saturday shift, Welder" }]);
    expect(stopped.find((beat) => beat.title === "Saturday shift booked at the Welder")!.at).toBe(noon);
    // the other paid move was planned on Monday, so it stays where it was
    expect(stopped.find((beat) => beat.title === "PO-9 comes sooner")!.at).toBe(week.start);
  });

  it("gives a move that costs nothing a line of its own", () => {
    const told = weekStory(week, undefined, [{ at: noon, title: "Bruno is sent to the Saw", where: "saw" }]);
    expect(told.find((beat) => beat.title === "Bruno is sent to the Saw")).toMatchObject({
      at: noon,
      where: "saw",
      detail: "Your move, with the clock stopped."
    });
    expect(weekStory(week).some((beat) => beat.title.includes("is sent"))).toBe(false);
  });
});

describe("workedShare", () => {
  const H = 3_600_000;
  // open 08:00 to 16:00 on two days running
  const open = [
    { start: 8 * H, end: 16 * H },
    { start: 32 * H, end: 40 * H }
  ];

  it("counts a step that runs over a night in open hours, not hours on the clock", () => {
    // 9 hours of work from 08:00: 8 today, 1 tomorrow
    expect(workedShare(open, 8 * H, 33 * H, 12 * H)).toBeCloseTo(4 / 9);
    expect(workedShare(open, 8 * H, 33 * H, 16 * H)).toBeCloseTo(8 / 9);
  });

  it("stands still through the night", () => {
    expect(workedShare(open, 8 * H, 33 * H, 24 * H)).toBe(workedShare(open, 8 * H, 33 * H, 16 * H));
    expect(workedShare(open, 8 * H, 33 * H, 32 * H)).toBe(workedShare(open, 8 * H, 33 * H, 16 * H));
  });

  it("is 0 at the start and 1 at the end, and falls back to the clock for a step outside open hours", () => {
    expect(workedShare(open, 8 * H, 33 * H, 8 * H)).toBe(0);
    expect(workedShare(open, 8 * H, 33 * H, 33 * H)).toBe(1);
    expect(workedShare(open, 17 * H, 19 * H, 18 * H)).toBeCloseTo(0.5);
    expect(workedShare(open, 17 * H, 17 * H, 17 * H)).toBe(0);
  });
});

describe("stationsAt", () => {
  const week = reports(7, busyWeek)[0]!;
  const slot = week.slots.find((s) => s.end - s.start > 2 * 3_600_000)!;
  const open = week.openHours[slot.stationId]!;

  it("names the job and step a station is on, and how far through it is", () => {
    const inside = open.find((w) => w.start < slot.end && w.end > slot.start)!;
    const t = Math.max(slot.start, inside.start) + 60_000;
    const now = stationsAt(week, t)[slot.stationId]!;
    expect(now.state).toBe("running");
    expect(now.jobId).toBe(slot.jobId);
    expect(now.step).toBe(slot.name);
    expect(now.share).toBeGreaterThanOrEqual(0);
    expect(now.share).toBeLessThan(1);
  });

  it("every station is closed in the night before the week opens, and says when it opens", () => {
    for (const [id, now] of Object.entries(stationsAt(week, week.start + 60_000))) {
      expect(["closed", "down"]).toContain(now.state);
      if (now.state === "closed") expect(now.opensAt).toBe(week.openHours[id]![0]!.start);
    }
  });

  it("a step that runs over a night is paused, not running, while the station is closed", () => {
    const over = week.slots.find((s) => {
      const windows = week.openHours[s.stationId]!;
      return windows.some((w) => w.end > s.start && w.end < s.end);
    });
    expect(over).toBeDefined();
    const shut = week.openHours[over!.stationId]!.find((w) => w.end > over!.start && w.end < over!.end)!.end + 60_000;
    const now = stationsAt(week, shut)[over!.stationId]!;
    expect(now.state).toBe("paused");
    expect(now.jobId).toBe(over!.jobId);
    expect(now.opensAt).toBeGreaterThan(shut);
  });

  it("a job waits at a station only after its earlier step is done", () => {
    // A step with a gap after every earlier step of its job: one handed straight on never waits.
    const second = week.slots.find((s) => {
      const earlier = week.slots.filter((o) => o.jobId === s.jobId && o.start < s.start);
      return earlier.length > 0 && earlier.every((o) => o.end < s.start - 120_000);
    });
    expect(second).toBeDefined();
    if (!second) return;
    const before = week.slots.filter((o) => o.jobId === second.jobId && o.start < second.start);
    const lastEnd = Math.max(...before.map((o) => o.end));
    expect(stationsAt(week, lastEnd - 60_000)[second.stationId]!.waiting).not.toContain(second.jobId);
    expect(stationsAt(week, lastEnd + 60_000)[second.stationId]!.waiting).toContain(second.jobId);
  });

  it("a broken station is down until it is repaired", () => {
    const broken = [1, 7, 42, 99, 2024, 5, 6, 8].flatMap((seed) => reports(seed, busyWeek)).find((r) => r.down);
    expect(broken).toBeDefined();
    if (!broken) return;
    const id = broken.down!.stationId;
    expect(stationsAt(broken, broken.start + 9 * 3_600_000)[id]!.state).toBe("down");
    expect(stationsAt(broken, broken.down!.until + 60_000)[id]!.state).not.toBe("down");
  });
});

describe("what a station waits for, and how hard it worked", () => {
  const week = reports(7, busyWeek)[0]!;

  it("names the next job a station will take and where that job is now", () => {
    const later = week.slots.find((s) =>
      week.slots.some(
        (o) => o.jobId === s.jobId && o.stationId !== s.stationId && o.end <= s.start && o.end - o.start > 3_600_000
      )
    )!;
    const feeder = week.slots.find(
      (o) => o.jobId === later.jobId && o.stationId !== later.stationId && o.end <= later.start
    )!;
    const t = feeder.start + 60_000;
    const next = stationsAt(week, t)[later.stationId]!.next;
    expect(next).not.toBeNull();
    expect(next!.at).toBeGreaterThan(t);
    const mine = week.slots
      .filter((s) => s.stationId === later.stationId && s.start > t)
      .sort((a, b) => a.start - b.start)[0]!;
    expect(next!.jobId).toBe(mine.jobId);
    if (mine.jobId === later.jobId) expect(next!.from).toBe(feeder.stationId);
  });

  it("has no next job once a station's last step of the week has begun", () => {
    const last = [...week.slots].sort((a, b) => b.start - a.start)[0]!;
    expect(stationsAt(week, last.start + 60_000)[last.stationId]!.next).toBeNull();
  });

  it("never counts more busy hours than open hours, and counts none where nothing ran", () => {
    for (const report of reports(42, busyWeek)) {
      for (const load of stationLoads(report)) {
        expect(load.busy).toBeLessThanOrEqual(load.open + 1e-6);
        expect(load.share).toBeGreaterThanOrEqual(0);
        expect(load.share).toBeLessThanOrEqual(1 + 1e-9);
        if (!report.slots.some((slot) => slot.stationId === load.stationId)) expect(load.busy).toBe(0);
      }
    }
  });

  it("counts the Saturday the player paid for as open hours", () => {
    const welder = stationLoads(week).find((load) => load.stationId === "welder")!;
    const saw = stationLoads(week).find((load) => load.stationId === "saw")!;
    expect(welder.open).toBe(saw.open + 8);
  });
});

describe("the week's timeline", () => {
  it("runs from 0 to 1, never goes back, and turns a place back into its instant", () => {
    for (const week of [...reports(7, busyWeek), ...reports(99, advanceWeek)]) {
      const axis = timeAxis(week);
      const { start, end } = playRange(week);
      expect(axis.toShare(start)).toBe(0);
      expect(axis.toShare(end)).toBeCloseTo(1, 9);
      let last = -1;
      for (let step = 0; step <= 200; step += 1) {
        const t = start + ((end - start) * step) / 200;
        const share = axis.toShare(t);
        expect(share).toBeGreaterThanOrEqual(last);
        last = share;
        expect(Math.abs(axis.toTime(share) - t)).toBeLessThan(1000);
      }
      expect(axis.toTime(-1)).toBe(start);
      expect(axis.toTime(2)).toBe(end);
    }
  });

  it("gives an open hour more room than a night hour", () => {
    const week = reports(7, busyWeek)[0]!;
    const axis = timeAxis(week);
    const open = week.openHours.saw![0]!;
    const day = axis.toShare(open.start + 3_600_000) - axis.toShare(open.start);
    const night = axis.toShare(open.end + 2 * 3_600_000) - axis.toShare(open.end + 3_600_000);
    expect(day).toBeGreaterThan(night * 5);
  });
});

describe("a station with nobody at it", () => {
  const emptyDays = (days: number[]) => (state: GameState) => {
    for (let guard = 0; guard < 20; guard++) {
      const order = currentPlan(state).items.flatMap((item) => item.plannedOrders)[0];
      if (!order) break;
      state = applyMove(state, { type: "release", plannedOrderId: order.id }).state;
    }
    for (const day of days) state = applyMove(state, { type: "assign", personId: "dara", day, stationId: null }).state;
    return advanceWeek(state);
  };
  // The bench's work is done by Tuesday night, so Wednesday and Thursday hold nothing up; Monday and Tuesday do.
  const week = emptyDays([2, 3])(newGame(7)).history[0]!;
  const lateStart = emptyDays([0, 1])(newGame(7)).history[0]!;
  const wednesday = week.start + 2 * 86_400_000;

  it("is not told when no job needs the station", () => {
    let idle = newGame(7);
    for (const day of [2, 3]) idle = applyMove(idle, { type: "assign", personId: "dara", day, stationId: null }).state;
    const quiet = advanceWeek(idle).history[0]!;
    expect(quiet.slots).toEqual([]);
    expect(quiet.crew.bench![2]).toEqual([]);
    expect(weekStory(quiet).some((beat) => beat.title.startsWith("Nobody at the"))).toBe(false);
  });

  it("is not told for days after the station's last work is done", () => {
    expect(week.workUntil.bench).toBeLessThanOrEqual(wednesday + 8 * 3_600_000);
    expect(week.crew.bench![2]).toEqual([]);
    expect(weekStory(week).some((beat) => beat.title.startsWith("Nobody at the"))).toBe(false);
  });

  it("reads as unstaffed in shop hours, as closed at night, and staffed again on Friday", () => {
    expect(stationsAt(week, wednesday + 10 * 3_600_000).bench!.state).toBe("unstaffed");
    expect(stationsAt(week, wednesday + 10 * 3_600_000).bench!.crew).toEqual([]);
    expect(stationsAt(week, wednesday + 20 * 3_600_000).bench!.state).not.toBe("unstaffed");
    const friday = stationsAt(week, week.start + 4 * 86_400_000 + 10 * 3_600_000).bench!;
    expect(["running", "idle"]).toContain(friday.state);
    expect(friday.crew).toEqual(["Dara"]);
    expect(stationsAt(week, wednesday + 10 * 3_600_000).saw!.state).not.toBe("unstaffed");
  });

  it("is told once for the run of empty days, at the hour the shift would have begun", () => {
    const lines = weekStory(lateStart).filter((beat) => beat.title.startsWith("Nobody at the"));
    expect(lines.map((beat) => beat.title)).toEqual(["Nobody at the Assembly Bench, Mon to Tue"]);
    expect(lines[0]!.at).toBe(lateStart.start + 8 * 3_600_000);
    expect(lines[0]!.where).toBe("bench");
    expect(weekStory(reports(7, busyWeek)[0]!).some((beat) => beat.title.startsWith("Nobody at the"))).toBe(false);
  });
});
