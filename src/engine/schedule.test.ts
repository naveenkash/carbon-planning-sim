// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

// 2027-01-06 is a Wednesday and the plant is on UTC, so a work center on the
// stock week (Monday to Friday, 08:00 to 16:00) first opens at 08:00 that day.

import { parseAbsolute } from "@internationalized/date";
import * as fc from "fast-check";
import { describe, expect, it } from "vitest";
import {
  emptyScenario,
  type Scenario,
  type ScenarioJob,
  type ScenarioRoutingStep,
  scenarioItem
} from "./scenario.ts";
import { scheduleScenario } from "./schedule.ts";

const TODAY = "2027-01-06";
const at = (iso: string) =>
  parseAbsolute(`${iso}:00Z`, "UTC").toDate().getTime();

const step = (
  id: string,
  processId: string,
  hours: number,
  overrides: Partial<ScenarioRoutingStep> = {}
): ScenarioRoutingStep => ({
  id,
  name: id,
  processId,
  order: "After Previous",
  setupTime: 0,
  setupUnit: "Total Hours",
  laborTime: hours,
  laborUnit: "Total Hours",
  machineTime: 0,
  machineUnit: "Total Hours",
  ...overrides
});

const job = (
  id: string,
  overrides: Partial<ScenarioJob> = {}
): ScenarioJob => ({
  id,
  itemId: "part",
  quantity: 1,
  dueDate: null,
  deadlineType: "No Deadline",
  priority: 1,
  ...overrides
});

const center = (id: string, overrides = {}) => ({
  id,
  name: id,
  alwaysOn: false,
  shifts: [],
  ...overrides
});

/** One Make item `part` with `routing`, and one work center per process. */
function shop(
  routing: ScenarioRoutingStep[],
  scenario: Partial<Scenario> = {}
): Scenario {
  const processIds = [...new Set(routing.map((s) => s.processId))];
  return emptyScenario(TODAY, {
    items: [scenarioItem({ id: "part", replenishment: "Make", routing })],
    processes: processIds.map((id) => ({
      id,
      name: id,
      workCenterIds: [`${id}-1`]
    })),
    workCenters: processIds.map((id) => center(`${id}-1`)),
    jobs: [job("job1")],
    ...scenario
  });
}

const op = (scenario: Scenario, id: string) => {
  const found = scheduleScenario(scenario).operations.find((o) => o.id === id);
  if (!found) throw new Error(`No operation ${id}`);
  return found;
};

describe("scheduleScenario", () => {
  it("takes setup plus the longer of labor and machine time", () => {
    const scenario = shop([
      step("cut", "saw", 2, {
        setupTime: 1,
        machineTime: 3
      })
    ]);
    const cut = op(scenario, "job1:cut");
    expect(cut.durationHours).toBe(4);
    expect(cut.start).toBe(at("2027-01-06T08:00"));
    expect(cut.end).toBe(at("2027-01-06T12:00"));
    expect(cut.workCenterId).toBe("saw-1");
  });

  it("scales time per piece by the job quantity, but not the setup", () => {
    const scenario = shop(
      [
        step("cut", "saw", 30, {
          laborUnit: "Minutes/Piece",
          setupTime: 1
        })
      ],
      { jobs: [job("job1", { quantity: 4 })] }
    );
    expect(op(scenario, "job1:cut").durationHours).toBe(3);
  });

  it("starts an After Previous operation when the one before it ends", () => {
    const scenario = shop([step("cut", "saw", 2), step("weld", "welder", 3)]);
    expect(op(scenario, "job1:weld").start).toBe(op(scenario, "job1:cut").end);
  });

  it("runs a With Previous operation alongside the one before it", () => {
    const scenario = shop([
      step("cut", "saw", 2),
      step("drill", "drill", 3, { order: "With Previous" }),
      step("weld", "welder", 1)
    ]);
    expect(op(scenario, "job1:drill").start).toBe(at("2027-01-06T08:00"));
    // the next operation waits for both
    expect(op(scenario, "job1:weld").start).toBe(at("2027-01-06T11:00"));
  });

  it("runs one operation at a time on a work center and says who it waits for", () => {
    const scenario = shop([step("cut", "saw", 3)], {
      jobs: [job("job1"), job("job2")]
    });
    const second = op(scenario, "job2:cut");
    expect(second.start).toBe(op(scenario, "job1:cut").end);
    expect(second.scheduleNote).toContain("job1");
    expect(op(scenario, "job1:cut").dispatchPriority).toBe(1);
    expect(second.dispatchPriority).toBe(2);
  });

  it("orders jobs by deadline type, due date, priority, then age", () => {
    const scenario = shop([step("cut", "saw", 1)], {
      jobs: [
        job("oldest"),
        job("urgent", { priority: 0 }),
        job("friday", { deadlineType: "Hard Deadline", dueDate: "2027-01-15" }),
        job("monday", { deadlineType: "Hard Deadline", dueDate: "2027-01-11" }),
        job("soft", { deadlineType: "Soft Deadline", dueDate: "2027-01-07" }),
        job("asap", { deadlineType: "ASAP" }),
        job("youngest")
      ]
    });
    expect(
      scheduleScenario(scenario).jobs.map((j) => [j.jobId, j.decidedBy])
    ).toEqual([
      ["asap", null],
      ["monday", "deadlineType"],
      ["friday", "dueDate"],
      ["soft", "deadlineType"],
      ["urgent", "deadlineType"],
      ["oldest", "priority"],
      ["youngest", "createdAt"]
    ]);
  });

  it("stops at the end of the shift and goes on the next working day", () => {
    const scenario = shop([step("cut", "saw", 12)]);
    const cut = op(scenario, "job1:cut");
    expect(cut.start).toBe(at("2027-01-06T08:00"));
    expect(cut.end).toBe(at("2027-01-07T12:00"));
  });

  it("skips the weekend and a holiday", () => {
    // Wednesday, Thursday and Friday give 24 hours; the next 4 fall on Monday
    const routing = [step("cut", "saw", 28)];
    expect(op(shop(routing), "job1:cut").end).toBe(at("2027-01-11T12:00"));
    expect(
      op(shop(routing, { holidays: ["2027-01-07"] }), "job1:cut").end
    ).toBe(at("2027-01-12T12:00"));
  });

  it("keeps an always-on work center running through nights and holidays", () => {
    const scenario = shop([step("cut", "saw", 28)], {
      workCenters: [center("saw-1", { alwaysOn: true })],
      holidays: ["2027-01-06"]
    });
    const cut = op(scenario, "job1:cut");
    expect(cut.start).toBe(at("2027-01-06T00:00"));
    expect(cut.end).toBe(at("2027-01-07T04:00"));
  });

  it("opens a work center only in its own shifts", () => {
    const scenario = shop([step("cut", "saw", 3)], {
      // Saturdays, 10:00 to 12:00
      workCenters: [
        center("saw-1", {
          shifts: [{ dayOfWeek: 6, startTime: "10:00", endTime: "12:00" }]
        })
      ]
    });
    const cut = op(scenario, "job1:cut");
    expect(cut.start).toBe(at("2027-01-09T10:00"));
    expect(cut.end).toBe(at("2027-01-16T11:00"));
  });

  it("gives the work to the work center that finishes it first", () => {
    const scenario = shop([step("cut", "saw", 3)], {
      processes: [
        { id: "saw", name: "saw", workCenterIds: ["saw-1", "saw-2"] }
      ],
      workCenters: [center("saw-1"), center("saw-2")],
      jobs: [job("job1"), job("job2"), job("job3")]
    });
    const result = scheduleScenario(scenario);
    const byId = new Map(result.operations.map((o) => [o.id, o]));
    expect(byId.get("job1:cut")!.start).toBe(at("2027-01-06T08:00"));
    expect(byId.get("job2:cut")!.start).toBe(at("2027-01-06T08:00"));
    expect(byId.get("job2:cut")!.workCenterId).not.toBe(
      byId.get("job1:cut")!.workCenterId
    );
    expect(byId.get("job3:cut")!.start).toBe(at("2027-01-06T11:00"));
  });

  it("flags a job that ends after its due date, on the last day it is not late", () => {
    const due = (dueDate: string) =>
      shop([step("cut", "saw", 12)], {
        jobs: [job("job1", { deadlineType: "Hard Deadline", dueDate })]
      });
    // it ends on Thursday 7 January
    const onTime = scheduleScenario(due("2027-01-07"));
    expect(onTime.jobs[0]).toMatchObject({
      late: false,
      projectedFinishDay: "2027-01-07"
    });
    expect(onTime.operations[0]!.hasConflict).toBe(false);

    const late = scheduleScenario(due("2027-01-06"));
    expect(late.jobs[0]!.late).toBe(true);
    expect(late.operations[0]!.hasConflict).toBe(true);
    expect(late.operations[0]!.conflictReason).toBe(
      "Finishes 2027-01-07 but the job is due 2027-01-06 — waited for the work center to be available"
    );
    // a late operation still has its slot
    expect(late.operations[0]!.end).toBe(at("2027-01-07T12:00"));
  });

  it("never calls a job late when its deadline type promises no date", () => {
    const scenario = shop([step("cut", "saw", 12)], {
      jobs: [job("job1", { deadlineType: "ASAP", dueDate: "2027-01-06" })]
    });
    const result = scheduleScenario(scenario);
    expect(result.jobs[0]).toMatchObject({
      late: false,
      committedDueDate: null
    });
    expect(result.operations[0]!.needBy).toBeNull();
  });

  it("targets the last operation at the job's due date and the others before it", () => {
    const scenario = shop([step("cut", "saw", 4), step("weld", "welder", 4)], {
      jobs: [
        job("job1", { deadlineType: "Hard Deadline", dueDate: "2027-01-20" })
      ]
    });
    expect(op(scenario, "job1:weld").needBy).toBe("2027-01-20");
    expect(op(scenario, "job1:cut").needBy! < "2027-01-20").toBe(true);
  });

  it("gives an operation whose process has no work center a reason and no slot", () => {
    const scenario = shop([step("cut", "saw", 2), step("weld", "welder", 2)], {
      processes: [
        { id: "saw", name: "Sawing", workCenterIds: ["saw-1"] },
        { id: "welder", name: "Welding", workCenterIds: [] }
      ],
      workCenters: [center("saw-1")]
    });
    const weld = op(scenario, "job1:weld");
    expect(weld.start).toBeNull();
    expect(weld.workCenterId).toBeNull();
    expect(weld.hasConflict).toBe(true);
    expect(weld.conflictReason).toBe(
      "No work centers found for process Welding"
    );
    expect(op(scenario, "job1:cut").start).toBe(at("2027-01-06T08:00"));
  });

  it("schedules a job with no routing as no operations", () => {
    const result = scheduleScenario(shop([]));
    expect(result.operations).toEqual([]);
    expect(result.jobs[0]).toMatchObject({
      projectedFinish: null,
      late: false
    });
  });

  it("holds no capacity for an operation with no time", () => {
    const scenario = shop([step("mark", "saw", 0), step("cut", "saw", 2)]);
    expect(op(scenario, "job1:cut").start).toBe(at("2027-01-06T08:00"));
  });

  it("lists a work center's open hours up to a week past the last end", () => {
    const result = scheduleScenario(shop([step("cut", "saw", 2)]));
    const hours = result.openHours["saw-1"]!;
    expect(hours[0]).toEqual({
      start: at("2027-01-06T08:00"),
      end: at("2027-01-06T16:00")
    });
    expect(hours.at(-1)!.end).toBeLessThanOrEqual(result.displayEnd);
    expect(result.displayEnd).toBe(at("2027-01-13T10:00"));
  });
});

describe("for any shop, scheduleScenario", () => {
  const shape = fc.record({
    centers: fc.array(fc.boolean(), { minLength: 1, maxLength: 3 }),
    routing: fc.array(
      fc.record({
        center: fc.nat(2),
        hours: fc.integer({ min: 0, max: 30 }),
        withPrevious: fc.boolean()
      }),
      { minLength: 1, maxLength: 4 }
    ),
    jobs: fc.array(
      fc.record({
        quantity: fc.integer({ min: 1, max: 3 }),
        priority: fc.nat(3),
        due: fc.option(fc.integer({ min: 0, max: 20 }), { nil: null })
      }),
      { minLength: 1, maxLength: 5 }
    )
  });

  const build = (
    value: typeof shape extends fc.Arbitrary<infer T> ? T : never
  ) =>
    emptyScenario(TODAY, {
      items: [
        scenarioItem({
          id: "part",
          replenishment: "Make",
          routing: value.routing.map((r, index) =>
            step(`s${index}`, `p${r.center % value.centers.length}`, r.hours, {
              order: r.withPrevious ? "With Previous" : "After Previous"
            })
          )
        })
      ],
      processes: value.centers.map((_, index) => ({
        id: `p${index}`,
        name: `p${index}`,
        workCenterIds: [`c${index}`]
      })),
      workCenters: value.centers.map((alwaysOn, index) =>
        center(`c${index}`, { alwaysOn })
      ),
      jobs: value.jobs.map((j, index) =>
        job(`job${index}`, {
          quantity: j.quantity,
          priority: j.priority,
          deadlineType: j.due === null ? "No Deadline" : "Hard Deadline",
          dueDate:
            j.due === null
              ? null
              : `2027-01-${String(6 + j.due).padStart(2, "0")}`
        })
      )
    });

  const holds = (law: (scenario: Scenario) => void) =>
    fc.assert(
      fc.property(shape, (value) => law(build(value))),
      { seed: 1, numRuns: 150 }
    );

  it("runs one operation at a time on a work center", () => {
    holds((scenario) => {
      const byCenter = new Map<string, [number, number][]>();
      for (const o of scheduleScenario(scenario).operations) {
        if (o.start === null || o.end === null || !o.workCenterId) continue;
        // an operation with no time holds no capacity
        if (o.end === o.start) continue;
        const list = byCenter.get(o.workCenterId) ?? [];
        list.push([o.start, o.end]);
        byCenter.set(o.workCenterId, list);
      }
      for (const spans of byCenter.values()) {
        spans.sort((a, b) => a[0] - b[0]);
        for (let i = 1; i < spans.length; i++) {
          expect(spans[i]![0]).toBeGreaterThanOrEqual(spans[i - 1]![1]);
        }
      }
    });
  });

  it("gives every operation with work a slot or a reason it has none", () => {
    holds((scenario) => {
      for (const o of scheduleScenario(scenario).operations) {
        if (o.durationHours === 0) continue;
        if (o.start === null) {
          expect(o.conflictReason).toMatch(/\S/);
        } else {
          expect(o.end!).toBeGreaterThan(o.start);
        }
      }
    });
  });

  it("starts no After Previous operation before the one before it ends", () => {
    holds((scenario) => {
      const routing = scenario.items[0]!.routing;
      const result = scheduleScenario(scenario);
      const byId = new Map(result.operations.map((o) => [o.id, o]));
      for (const j of scenario.jobs) {
        for (let i = 1; i < routing.length; i++) {
          if (routing[i]!.order !== "After Previous") continue;
          const current = byId.get(`${j.id}:${routing[i]!.id}`)!;
          const before = byId.get(`${j.id}:${routing[i - 1]!.id}`)!;
          if (current.start === null || before.end === null) continue;
          expect(current.start).toBeGreaterThanOrEqual(before.end);
        }
      }
    });
  });
});

describe("scheduleScenario with work already done", () => {
  // TODAY is a Wednesday; the stock day is 08:00 to 16:00.
  const routing = [
    step("cut", "saw", 4, { setupTime: 2, laborUnit: "Hours/Piece" }),
    step("weld", "welder", 3)
  ];
  const tenUnits = (quantityComplete?: Record<string, number>) =>
    shop(routing, {
      jobs: [job("job1", { quantity: 10, quantityComplete })]
    });

  it("books the whole operation, setup included, when no unit is through", () => {
    expect(op(tenUnits(), "job1:cut").durationHours).toBe(42);
    expect(op(tenUnits({ cut: 0 }), "job1:cut").durationHours).toBe(42);
  });

  it("books only the units left, and no setup, once one unit is through", () => {
    expect(op(tenUnits({ cut: 1 }), "job1:cut").durationHours).toBe(36);
    expect(op(tenUnits({ cut: 9 }), "job1:cut").durationHours).toBeCloseTo(
      4,
      9
    );
    // the slot itself is that short: four hours from Wednesday 08:00
    expect(op(tenUnits({ cut: 9 }), "job1:cut").end).toBe(
      at("2027-01-06T12:00")
    );
  });

  it("leaves a finished operation out, and the next one starts now", () => {
    const schedule = scheduleScenario(tenUnits({ cut: 10 }));
    expect(schedule.operations.map((o) => o.id)).toEqual(["job1:weld"]);
    expect(schedule.operations[0]!.start).toBe(at("2027-01-06T08:00"));
  });

  it("treats more units through than the job has as finished", () => {
    const schedule = scheduleScenario(tenUnits({ cut: 11 }));
    expect(schedule.operations.map((o) => o.id)).toEqual(["job1:weld"]);
  });

  it("counts scrap units as work still to do", () => {
    const scenario = shop(routing, {
      jobs: [
        job("job1", {
          quantity: 10,
          scrapQuantity: 2,
          quantityComplete: { cut: 10 }
        })
      ]
    });
    expect(op(scenario, "job1:cut").durationHours).toBeCloseTo(8, 9);
  });

  it.each([
    ["a negative count", -3],
    ["NaN", Number.NaN],
    ["an infinite count", Number.POSITIVE_INFINITY]
  ])("reads %s as no unit through", (_name, count) => {
    expect(op(tenUnits({ cut: count }), "job1:cut").durationHours).toBe(42);
  });

  it("ignores a count for a step the routing does not have", () => {
    expect(op(tenUnits({ paint: 10 }), "job1:cut").durationHours).toBe(42);
  });

  it("gives a job with every operation done no operation and no finish", () => {
    const schedule = scheduleScenario(tenUnits({ cut: 10, weld: 10 }));
    expect(schedule.operations).toEqual([]);
    expect(schedule.jobs[0]).toMatchObject({
      jobId: "job1",
      projectedFinish: null,
      late: false
    });
  });

  it("frees the machine a finished operation would have held", () => {
    const scenario = shop(routing, {
      jobs: [
        job("job1", { quantity: 10, quantityComplete: { cut: 10 } }),
        job("job2", { quantity: 1 })
      ]
    });
    expect(op(scenario, "job2:cut").start).toBe(at("2027-01-06T08:00"));
  });
});

// The people board, as Resource Planning writes it: who is at which work
// center on which day. 2027-01-06 is a Wednesday.
describe("scheduleScenario with people", () => {
  const person = (id: string, overrides = {}) => ({
    id,
    name: id,
    abilities: [],
    shifts: [],
    ...overrides
  });
  const at1 = (personId: string, date: string, overrides = {}) => ({
    personId,
    workCenterId: "saw-1",
    date,
    ...overrides
  });
  const staffed = (scenario: Partial<Scenario>, hours = 6, setupTime = 0) =>
    shop([step("cut", "saw", hours, { setupTime })], {
      requiresStaffing: true,
      people: [person("ana"), person("ben")],
      ...scenario
    });

  it("places nothing at a work center nobody is assigned to, when the plant requires staffing", () => {
    const cut = op(staffed({}), "job1:cut");
    expect(cut.start).toBeNull();
    expect(cut.workCenterId).toBeNull();
    expect(cut.conflictReason).toBe("No operator assigned");
    expect(cut.operators).toEqual([]);
  });

  it("runs unstaffed work when the plant does not require staffing", () => {
    const cut = op(staffed({ requiresStaffing: false }), "job1:cut");
    expect(cut.start).toBe(at("2027-01-06T08:00"));
    expect(cut.operators).toEqual([]);
  });

  it("runs the work on the day a person is assigned, and names the person", () => {
    const cut = op(
      staffed({ assignments: [at1("ana", "2027-01-07")] }),
      "job1:cut"
    );
    expect(cut.start).toBe(at("2027-01-07T08:00"));
    expect(cut.end).toBe(at("2027-01-07T14:00"));
    expect(cut.operators).toEqual(["ana"]);
  });

  it("two people at one work center share the labor, but not the setup", () => {
    const cut = op(
      staffed(
        {
          assignments: [
            at1("ana", "2027-01-06"),
            at1("ben", "2027-01-06")
          ]
        },
        6,
        1
      ),
      "job1:cut"
    );
    // 1 h of setup, then 6 h of labor by two people: 3 h.
    expect(cut.start).toBe(at("2027-01-06T08:00"));
    expect(cut.end).toBe(at("2027-01-06T12:00"));
    expect(cut.operators).toEqual(["ana", "ben"]);
  });

  it("carries work over the days a person is away to the next day they are assigned", () => {
    const cut = op(
      staffed(
        {
          assignments: [
            at1("ana", "2027-01-06"),
            at1("ana", "2027-01-08")
          ]
        },
        12
      ),
      "job1:cut"
    );
    expect(cut.start).toBe(at("2027-01-06T08:00"));
    expect(cut.end).toBe(at("2027-01-08T12:00"));
  });

  it("an absent person does not staff the work center that day", () => {
    const cut = op(
      staffed({
        assignments: [at1("ana", "2027-01-06"), at1("ana", "2027-01-07")],
        absences: [{ personId: "ana", date: "2027-01-06" }]
      }),
      "job1:cut"
    );
    expect(cut.start).toBe(at("2027-01-07T08:00"));
  });

  it("a split day gives the work center only the hours the person has there", () => {
    const cut = op(
      staffed({
        assignments: [
          at1("ana", "2027-01-06", { hours: 4 }),
          at1("ana", "2027-01-07")
        ]
      }),
      "job1:cut"
    );
    // 4 h on Wednesday, the last 2 h on Thursday.
    expect(cut.start).toBe(at("2027-01-06T08:00"));
    expect(cut.end).toBe(at("2027-01-07T10:00"));
  });

  it("overtime lengthens the person's day, inside the work center's hours", () => {
    const late = [3, 4].map((dayOfWeek) => ({
      dayOfWeek,
      startTime: "08:00",
      endTime: "20:00"
    }));
    const base = {
      workCenters: [center("saw-1", { shifts: late })],
      assignments: [at1("ana", "2027-01-06", { overtimeHours: 2 })]
    };
    expect(op(staffed(base, 10), "job1:cut").end).toBe(at("2027-01-06T18:00"));
    // With no overtime the person leaves at 16:00 though the saw stays open.
    const plain = staffed(
      { ...base, assignments: [at1("ana", "2027-01-06"), at1("ana", "2027-01-07")] },
      10
    );
    expect(op(plain, "job1:cut").end).toBe(at("2027-01-07T10:00"));
  });

  it("a person's own shift lets them work a day the plant week leaves out", () => {
    const saturday = [{ dayOfWeek: 6, startTime: "08:00", endTime: "16:00" }];
    const cut = op(
      staffed({
        workCenters: [center("saw-1", { shifts: saturday })],
        people: [person("ana", { shifts: saturday })],
        assignments: [at1("ana", "2027-01-09")]
      }),
      "job1:cut"
    );
    expect(cut.start).toBe(at("2027-01-09T08:00"));
    expect(cut.end).toBe(at("2027-01-09T14:00"));
  });

  it("work that needs an ability waits for an assigned person who holds it", () => {
    const gated = (abilities: string[]) =>
      staffed({
        processes: [
          { id: "saw", name: "Sawing", workCenterIds: ["saw-1"], requiresAbility: true }
        ],
        people: [person("ana", { abilities }), person("ben")],
        assignments: [at1("ana", "2027-01-06")]
      });
    const refused = op(gated([]), "job1:cut");
    expect(refused.start).toBeNull();
    expect(refused.conflictReason).toBe("No qualified operator for Sawing");
    const done = op(gated(["saw"]), "job1:cut");
    expect(done.start).toBe(at("2027-01-06T08:00"));
    expect(done.operators).toEqual(["ana"]);
  });

  it("a person is never booked on two jobs at once", () => {
    const scenario = shop([step("cut", "saw", 3), step("weld", "welder", 3)], {
      requiresStaffing: true,
      people: [person("ana")],
      assignments: [
        at1("ana", "2027-01-06"),
        at1("ana", "2027-01-06", { workCenterId: "welder-1" })
      ],
      items: [
        scenarioItem({ id: "part", replenishment: "Make", routing: [step("cut", "saw", 3)] }),
        scenarioItem({ id: "other", replenishment: "Make", routing: [step("weld", "welder", 3)] })
      ],
      jobs: [job("job1"), job("job2", { itemId: "other" })]
    });
    const result = scheduleScenario(scenario);
    const cut = result.operations.find((o) => o.id === "job1:cut")!;
    const weld = result.operations.find((o) => o.id === "job2:weld")!;
    expect(cut.start).not.toBeNull();
    expect(weld.start).not.toBeNull();
    expect(weld.start! >= cut.end! || cut.start! >= weld.end!).toBe(true);
  });

  it("an empty board schedules exactly as a scenario with no people", () => {
    const plain = shop([step("cut", "saw", 6), step("weld", "welder", 5)]);
    const withPeople = { ...plain, people: [person("ana")], assignments: [], absences: [] };
    expect(scheduleScenario(withPeople)).toEqual(scheduleScenario(plain));
  });
});
