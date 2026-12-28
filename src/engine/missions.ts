// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { parseDate } from "@internationalized/date";
import { type PlanResult, planScenario } from "./plan.ts";
import { releasePlannedOrder } from "./release.ts";
import {
  emptyScenario,
  type Scenario,
  type ScenarioJob,
  type ScenarioRoutingStep,
  scenarioItem
} from "./scenario.ts";
import type { ScheduleResult } from "./schedule.ts";

/** What a mission's goal reads: the scenario as edited, and both results. */
export type MissionState = {
  scenario: Scenario;
  plan: PlanResult;
  schedule: ScheduleResult;
};

export type MissionGoal = {
  met: boolean;
  /** What is still wrong, or what the learner achieved. */
  status: string;
};

/** The id of every guided mission, in teaching order. */
export const MISSION_IDS = [
  "lead-time",
  "reorder-policies",
  "lot-sizing",
  "bom-explosion",
  "forecast-consumption",
  "expedite",
  "time-fence",
  "duration",
  "with-previous",
  "job-order",
  "calendars",
  "alternate-work-centers",
  "rush-order"
] as const;

export type MissionId = (typeof MISSION_IDS)[number];

export type Mission = {
  id: MissionId;
  title: string;
  /** Which half of the lab the mission opens on. */
  view: "planning" | "scheduling" | "both";
  /** The rule the mission teaches, in one or two sentences. */
  concept: string;
  /** What the learner must achieve. */
  task: string;
  scenario: Scenario;
  goal: (state: MissionState) => MissionGoal;
  /** One way to meet the goal; "Show the answer" applies it. */
  answer: (scenario: Scenario) => Scenario;
  /** What the answer changed, for the learner who asked to see it. */
  answerNote: string;
};

// A Monday. Planning weeks start on Sunday, so week 1 starts on 10 January.
const TODAY = "2027-01-04";
const day = (offset: number) =>
  parseDate(TODAY).add({ days: offset }).toString();

const hours = (
  id: string,
  name: string,
  processId: string,
  laborTime: number,
  overrides: Partial<ScenarioRoutingStep> = {}
): ScenarioRoutingStep => ({
  id,
  name,
  processId,
  order: "After Previous",
  setupTime: 0,
  setupUnit: "Total Hours",
  laborTime,
  laborUnit: "Total Hours",
  machineTime: 0,
  machineUnit: "Total Hours",
  ...overrides
});

const job = (
  id: string,
  itemId: string,
  overrides: Partial<ScenarioJob> = {}
): ScenarioJob => ({
  id,
  itemId,
  quantity: 1,
  dueDate: null,
  deadlineType: "No Deadline",
  priority: 1,
  ...overrides
});

const center = (id: string, name: string) => ({
  id,
  name,
  alwaysOn: false,
  shifts: []
});

const shortItems = (plan: PlanResult) =>
  plan.items.filter((item) => item.firstShortWeek !== null);
const lateOrders = (plan: PlanResult) =>
  plan.items.flatMap((item) => item.plannedOrders).filter((o) => o.isASAP);
const names = (scenario: Scenario, ids: string[]) =>
  ids
    .map((id) => scenario.items.find((item) => item.id === id)?.name ?? id)
    .join(", ");

/** No item runs short, and every planned order can still be released on time. */
function coveredOnTime({ scenario, plan }: MissionState): MissionGoal {
  const short = shortItems(plan);
  if (short.length > 0) {
    return {
      met: false,
      status: `Stock runs short: ${names(
        scenario,
        short.map((item) => item.itemId)
      )}.`
    };
  }
  const late = lateOrders(plan);
  if (late.length > 0) {
    return {
      met: false,
      status: `A planned order should already have been released: ${names(
        scenario,
        [...new Set(late.map((order) => order.itemId))]
      )}.`
    };
  }
  return { met: true, status: "Every demand is covered and on time." };
}

/** Every job with a promised date finishes on or before it. */
function noLateJob({ schedule }: MissionState): MissionGoal {
  const late = schedule.jobs.filter((scheduled) => scheduled.late);
  if (late.length > 0) {
    return {
      met: false,
      status: `Late: ${late
        .map((j) => `${j.jobId} ends ${j.projectedFinishDay}`)
        .join(", ")}.`
    };
  }
  return { met: true, status: "Every job finishes on time." };
}

const editItem = (
  scenario: Scenario,
  itemId: string,
  edit: (item: Scenario["items"][number]) => Scenario["items"][number]
): Scenario => ({
  ...scenario,
  items: scenario.items.map((item) => (item.id === itemId ? edit(item) : item))
});

const leadTime: Mission = {
  id: "lead-time",
  title: "Lead time decides when to order",
  view: "planning",
  concept:
    "MRP dates a planned order on the first day of the week its demand falls in, and releases it one lead time earlier. If that day is already past, the order is marked ASAP: it cannot arrive on time.",
  task: "A customer wants 20 wheels in three weeks, but the supplier takes four. Change what you can so that no planned order is ASAP.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "wheel",
        name: "Wheel",
        leadTimeDays: 28,
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "wheel", quantity: 20, promisedDate: day(21) }
    ]
  }),
  goal: coveredOnTime,
  answer: (scenario) =>
    editItem(scenario, "wheel", (item) => ({ ...item, leadTimeDays: 14 })),
  answerNote:
    "A faster supplier: the lead time is now 14 days. Promising the order later works too."
};

const reorderPolicies: Mission = {
  id: "reorder-policies",
  title: "Four ways to reorder",
  view: "planning",
  concept:
    "Manual Reorder orders nothing. Demand-Based Reorder covers the demand of each accumulation window. Fixed Reorder Quantity repeats one quantity until stock is back at the reorder point. Maximum Quantity fills up to a maximum once stock is below the reorder point.",
  task: "Brake pads sell 10 a week and nobody reorders them. Pick a policy so that stock never runs short, with no more than three planned orders.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "pad",
        name: "Brake Pad",
        leadTimeDays: 3,
        onHand: 15
      })
    ],
    salesOrders: [1, 2, 3, 4, 5, 6].map((week) => ({
      id: `SO-${week}`,
      itemId: "pad",
      quantity: 10,
      promisedDate: day(week * 7 + 2)
    }))
  }),
  goal: (state) => {
    const covered = coveredOnTime(state);
    if (!covered.met) return covered;
    const count = state.plan.items[0]?.plannedOrders.length ?? 0;
    return count <= 3
      ? { met: true, status: `Covered with ${count} planned orders.` }
      : {
          met: false,
          status: `Covered, but with ${count} planned orders. Order less often.`
        };
  },
  answer: (scenario) =>
    editItem(scenario, "pad", (item) => ({
      ...item,
      policy: {
        ...item.policy,
        reorderingPolicy: "Demand-Based Reorder",
        demandAccumulationPeriod: 3
      }
    })),
  answerNote:
    "Demand-Based Reorder with an accumulation period of 3 weeks: one order covers three weeks of demand."
};

const lotSizing: Mission = {
  id: "lot-sizing",
  title: "Minimum and multiple",
  view: "planning",
  concept:
    "MRP sizes an order to the shortfall, raises it to the minimum order quantity, then rounds it up to a whole multiple.",
  task: "The supplier sells chain in boxes of 25 and takes no order under 50. Make the planned order one the supplier accepts.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "chain",
        name: "Chain",
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "chain", quantity: 60, promisedDate: day(30) }
    ]
  }),
  goal: (state) => {
    const covered = coveredOnTime(state);
    if (!covered.met) return covered;
    const planned = state.plan.items[0]?.plannedOrders ?? [];
    const refused = planned.find(
      (order) => order.quantity < 50 || order.quantity % 25 !== 0
    );
    if (refused) {
      return {
        met: false,
        status: `The supplier refuses an order of ${refused.quantity}.`
      };
    }
    return planned.length > 0
      ? { met: true, status: "The supplier accepts every planned order." }
      : { met: false, status: "Nothing is planned." };
  },
  answer: (scenario) =>
    editItem(scenario, "chain", (item) => ({
      ...item,
      policy: { ...item.policy, minimumOrderQuantity: 50, orderMultiple: 25 }
    })),
  answerNote:
    "Minimum order quantity 50 and order multiple 25: the shortfall of 60 becomes an order of 75."
};

const bomExplosion: Mission = {
  id: "bom-explosion",
  title: "A bill of materials, level by level",
  view: "planning",
  concept:
    "MRP plans a parent first. Its planned Make order needs its components in the week it is released, so each level down is needed one lead time earlier than the level above.",
  task: "Ten bikes are promised. The bike is planned, but its wheels and frame are on Manual Reorder. Plan them, and make sure every order can still be released on time.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "bike",
        name: "Bike",
        replenishment: "Make",
        leadTimeDays: 7,
        policy: { reorderingPolicy: "Demand-Based Reorder" },
        bom: [
          { itemId: "wheel", quantity: 2 },
          { itemId: "frame", quantity: 1 }
        ]
      }),
      scenarioItem({ id: "wheel", name: "Wheel", leadTimeDays: 14 }),
      scenarioItem({ id: "frame", name: "Frame", leadTimeDays: 35 })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "bike", quantity: 10, promisedDate: day(37) }
    ]
  }),
  goal: coveredOnTime,
  answer: (scenario) => ({
    ...scenario,
    items: scenario.items.map((item) =>
      item.id === "bike"
        ? item
        : {
            ...item,
            leadTimeDays: Math.min(item.leadTimeDays, 21),
            policy: {
              ...item.policy,
              reorderingPolicy: "Demand-Based Reorder" as const
            }
          }
    )
  }),
  answerNote:
    "Wheels and frame are on Demand-Based Reorder. The frame is needed in the week the bike order is released, so its lead time had to come down to 21 days."
};

const forecastConsumption: Mission = {
  id: "forecast-consumption",
  title: "Orders consume the forecast",
  view: "planning",
  concept:
    "A forecast is demand until a real order replaces it. An order consumes the forecast of its own week first, then up to four weeks back, then one week forward. Only what is left of the forecast is planned.",
  task: "You forecast 20 saddles a week for weeks 2 to 5. An order for 30 is booked for week 10, too far away to touch the forecast, so MRP plans both: 110 in all. The customer is one you forecast. Move the order to where it consumes the forecast, so that total demand is 80.",
  scenario: emptyScenario(TODAY, {
    weeks: 12,
    items: [
      scenarioItem({
        id: "saddle",
        name: "Saddle",
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    forecasts: [2, 3, 4, 5].map((week) => ({
      itemId: "saddle",
      week,
      quantity: 20
    })),
    salesOrders: [
      { id: "SO-1", itemId: "saddle", quantity: 30, promisedDate: day(70) }
    ]
  }),
  goal: ({ plan }) => {
    const total = (plan.items[0]?.rows ?? []).reduce(
      (sum, row) => sum + row.orderDemand + row.forecastDemand,
      0
    );
    return total === 80
      ? { met: true, status: "The order replaced 30 of the forecast." }
      : { met: false, status: `Total demand is ${total}, not 80.` };
  },
  answer: (scenario) => ({
    ...scenario,
    salesOrders: scenario.salesOrders.map((line) => ({
      ...line,
      promisedDate: day(23)
    }))
  }),
  answerNote:
    "The order is now promised in week 3. It consumes 20 from week 3 and 10 from week 2."
};

const expedite: Mission = {
  id: "expedite",
  title: "Expedite and defer",
  view: "planning",
  concept:
    "MRP does not move an open order. It plans as if you will, and tells you: Expedite when an order lands after it is needed, Defer when it lands too early, Cancel when nothing needs it.",
  task: "A purchase order for 40 tyres is due in week 6, but the tyres are needed in week 3. Act on the message so that stock never runs short and no message is left.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "tyre",
        name: "Tyre",
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "tyre", quantity: 40, promisedDate: day(23) }
    ],
    purchaseOrders: [
      { id: "PO-1", itemId: "tyre", quantity: 40, dueDate: day(44) }
    ]
  }),
  goal: (state) => {
    const covered = coveredOnTime(state);
    if (!covered.met) return covered;
    const messages = state.plan.items.flatMap((item) => item.messages);
    return messages.length === 0
      ? { met: true, status: "The open order lands when it is needed." }
      : {
          met: false,
          status: `MRP still asks: ${messages.map((m) => m.type).join(", ")}.`
        };
  },
  answer: (scenario) => ({
    ...scenario,
    purchaseOrders: scenario.purchaseOrders.map((line) => ({
      ...line,
      dueDate: day(20)
    }))
  }),
  answerNote: "The purchase order is now due at the start of week 3."
};

const timeFence: Mission = {
  id: "time-fence",
  title: "The planning time fence",
  view: "planning",
  concept:
    "Inside the time fence the plan is frozen: MRP releases no new order there. An order needed sooner is placed at the end of the fence, and MRP shows the date it was really needed.",
  task: "The shop cannot react to anything in the next two weeks. Stop MRP from releasing a new order inside them.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "grip",
        name: "Grip",
        leadTimeDays: 0,
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "grip", quantity: 12, promisedDate: day(8) }
    ]
  }),
  goal: ({ scenario, plan }) => {
    const fence = day(14);
    const planned = plan.items.flatMap((item) => item.plannedOrders);
    if (planned.length === 0)
      return { met: false, status: "Nothing is planned." };
    const inside = planned.find((order) => order.releaseDate < fence);
    if (inside) {
      return {
        met: false,
        status: `An order is released on ${inside.releaseDate}, inside the two weeks.`
      };
    }
    const fenced = scenario.items.every(
      (item) => (item.timeFenceDays ?? 0) >= 14
    );
    return fenced
      ? { met: true, status: "No new order is released inside the fence." }
      : { met: false, status: "Use the time fence, not the dates." };
  },
  answer: (scenario) =>
    editItem(scenario, "grip", (item) => ({ ...item, timeFenceDays: 14 })),
  answerNote:
    "The item's planning time fence is 14 days. The order moved to the end of the fence, so stock runs short until then: a fence trades reaction for stability."
};

const duration: Mission = {
  id: "duration",
  title: "How long an operation takes",
  view: "scheduling",
  concept:
    "An operation takes its setup plus the longer of its labor and machine time. Time per piece is multiplied by the job quantity; setup is not.",
  task: "Twenty hubs must be turned today, but the job ends tomorrow. Shorten the right time so that it finishes today.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "hub",
        name: "Hub",
        replenishment: "Make",
        routing: [
          hours("turn", "Turn", "lathe", 20, {
            setupTime: 1,
            laborUnit: "Minutes/Piece",
            machineTime: 30,
            machineUnit: "Minutes/Piece"
          })
        ]
      })
    ],
    processes: [{ id: "lathe", name: "Turning", workCenterIds: ["lathe-1"] }],
    workCenters: [center("lathe-1", "Lathe 1")],
    jobs: [
      job("J-1", "hub", {
        quantity: 20,
        deadlineType: "Hard Deadline",
        dueDate: TODAY
      })
    ]
  }),
  goal: noLateJob,
  answer: (scenario) =>
    editItem(scenario, "hub", (item) => ({
      ...item,
      routing: item.routing.map((step) => ({ ...step, machineTime: 20 }))
    })),
  answerNote:
    "Machine time is now 20 minutes a piece. Labor was already 20, so cutting labor alone would have changed nothing: the longer of the two counts."
};

const withPrevious: Mission = {
  id: "with-previous",
  title: "After Previous and With Previous",
  view: "scheduling",
  concept:
    "An operation set to After Previous waits for the one before it. One set to With Previous runs alongside it, and the next operation waits for both.",
  task: "A frame is cut, drilled, then painted: 12 hours in a row, so it ends tomorrow. Cutting and drilling use different machines. Finish the frame today.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "frame",
        name: "Frame",
        replenishment: "Make",
        routing: [
          hours("cut", "Cut", "saw", 4),
          hours("drill", "Drill", "drill", 4),
          hours("paint", "Paint", "paint", 4)
        ]
      })
    ],
    processes: [
      { id: "saw", name: "Sawing", workCenterIds: ["saw-1"] },
      { id: "drill", name: "Drilling", workCenterIds: ["drill-1"] },
      { id: "paint", name: "Painting", workCenterIds: ["paint-1"] }
    ],
    workCenters: [
      center("saw-1", "Saw"),
      center("drill-1", "Drill"),
      center("paint-1", "Paint Booth")
    ],
    jobs: [
      job("J-1", "frame", { deadlineType: "Hard Deadline", dueDate: TODAY })
    ]
  }),
  goal: noLateJob,
  answer: (scenario) =>
    editItem(scenario, "frame", (item) => ({
      ...item,
      routing: item.routing.map((step) =>
        step.id === "drill" ? { ...step, order: "With Previous" } : step
      )
    })),
  answerNote:
    "Drill is now With Previous, so it runs while the frame is cut. Paint starts when both are done."
};

const jobOrderMission: Mission = {
  id: "job-order",
  title: "Which job goes first",
  view: "scheduling",
  concept:
    "A work center runs one operation at a time. Jobs claim it in this order: deadline type (ASAP, Hard, Soft, None), then the earlier due date, then the lower priority number, then the older job.",
  task: "Two jobs need the saw for a day each and both are due tomorrow. J-2 is for your biggest customer and must finish today. Keep both on time.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "rail",
        name: "Rail",
        replenishment: "Make",
        routing: [hours("cut", "Cut", "saw", 8)]
      })
    ],
    processes: [{ id: "saw", name: "Sawing", workCenterIds: ["saw-1"] }],
    workCenters: [center("saw-1", "Saw")],
    jobs: [
      job("J-1", "rail", { deadlineType: "Hard Deadline", dueDate: day(1) }),
      job("J-2", "rail", { deadlineType: "Hard Deadline", dueDate: day(1) })
    ]
  }),
  goal: (state) => {
    const onTime = noLateJob(state);
    if (!onTime.met) return onTime;
    const second = state.schedule.jobs.find((j) => j.jobId === "J-2");
    return second?.projectedFinishDay === TODAY
      ? { met: true, status: "J-2 finishes today and J-1 is still on time." }
      : {
          met: false,
          status: `J-2 ends ${second?.projectedFinishDay ?? "never"}, not today.`
        };
  },
  answer: (scenario) => ({
    ...scenario,
    jobs: scenario.jobs.map((j) => (j.id === "J-2" ? { ...j, priority: 0 } : j))
  }),
  answerNote:
    "J-2 has priority 0. Deadline type and due date were equal, so priority decided."
};

const calendars: Mission = {
  id: "calendars",
  title: "Shifts and holidays",
  view: "scheduling",
  concept:
    "Work is placed only in a work center's open hours: its own shifts, else Monday to Friday, 08:00 to 16:00. A holiday closes it for the day. A work center that is always on runs through nights and holidays.",
  task: "A 20-hour job on the press is due on Wednesday, and Tuesday is a holiday. The press can run unattended. Finish on time.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "crank",
        name: "Crank",
        replenishment: "Make",
        routing: [hours("press", "Press", "press", 20)]
      })
    ],
    processes: [{ id: "press", name: "Pressing", workCenterIds: ["press-1"] }],
    workCenters: [center("press-1", "Press")],
    holidays: [day(1)],
    jobs: [
      job("J-1", "crank", { deadlineType: "Hard Deadline", dueDate: day(2) })
    ]
  }),
  goal: noLateJob,
  answer: (scenario) => ({
    ...scenario,
    workCenters: scenario.workCenters.map((workCenter) => ({
      ...workCenter,
      alwaysOn: true
    }))
  }),
  answerNote:
    "The press is always on, so it runs through the night and the holiday. A longer shift works too."
};

const alternates: Mission = {
  id: "alternate-work-centers",
  title: "More than one work center",
  view: "scheduling",
  concept:
    "A process can run on any of its work centers. The scheduler gives each operation to the one that finishes it first, so work spreads across them.",
  task: "Three milling jobs of a day each are due tomorrow, and they queue on Mill 1. Mill 2 stands idle because the process does not list it. Put it to work.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "plate",
        name: "Plate",
        replenishment: "Make",
        routing: [hours("mill", "Mill", "mill", 8)]
      })
    ],
    processes: [{ id: "mill", name: "Milling", workCenterIds: ["mill-1"] }],
    workCenters: [center("mill-1", "Mill 1"), center("mill-2", "Mill 2")],
    jobs: ["J-1", "J-2", "J-3"].map((id) =>
      job(id, "plate", { deadlineType: "Hard Deadline", dueDate: day(1) })
    )
  }),
  goal: noLateJob,
  answer: (scenario) => ({
    ...scenario,
    processes: scenario.processes.map((process) => ({
      ...process,
      workCenterIds: ["mill-1", "mill-2"]
    }))
  }),
  answerNote: "Milling now lists Mill 1 and Mill 2."
};

const rushOrder: Mission = {
  id: "rush-order",
  title: "From plan to shop floor",
  view: "both",
  concept:
    "MRP only suggests. A planned Make order becomes a job when you release it, and only a job is scheduled. The schedule then tells you whether the shop can finish it by the date MRP assumed.",
  task: "Six trailers are promised in two weeks. Release the planned order, then make sure its job finishes on time: the welder is busy with a rack job marked ASAP, which nobody is waiting for.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "trailer",
        name: "Trailer",
        replenishment: "Make",
        leadTimeDays: 5,
        policy: { reorderingPolicy: "Demand-Based Reorder" },
        routing: [
          hours("weld", "Weld", "weld", 4, { laborUnit: "Hours/Piece" }),
          hours("fit", "Fit Out", "assembly", 2, { laborUnit: "Hours/Piece" })
        ]
      }),
      scenarioItem({
        id: "rack",
        name: "Rack",
        replenishment: "Make",
        routing: [hours("weld", "Weld", "weld", 80)]
      })
    ],
    processes: [
      { id: "weld", name: "Welding", workCenterIds: ["weld-1"] },
      { id: "assembly", name: "Assembly", workCenterIds: ["bench-1"] }
    ],
    workCenters: [center("weld-1", "Welder"), center("bench-1", "Bench")],
    salesOrders: [
      { id: "SO-1", itemId: "trailer", quantity: 6, promisedDate: day(14) }
    ],
    jobs: [job("J-1", "rack", { deadlineType: "ASAP" })]
  }),
  goal: (state) => {
    const trailerJobs = state.scenario.jobs.filter(
      (j) => j.itemId === "trailer"
    );
    if (trailerJobs.length === 0) {
      return { met: false, status: "The trailer order is still only planned." };
    }
    const covered = coveredOnTime(state);
    if (!covered.met) return covered;
    return noLateJob(state);
  },
  answer: (scenario) => {
    const order = planScenario(scenario)
      .items.find((item) => item.itemId === "trailer")
      ?.plannedOrders.at(0);
    const released = order ? releasePlannedOrder(scenario, order) : scenario;
    return {
      ...released,
      jobs: released.jobs.map((j) =>
        j.itemId === "rack" ? { ...j, deadlineType: "No Deadline" as const } : j
      )
    };
  },
  answerNote:
    "The planned order is released as a job. The rack job was ASAP, which outranks every deadline, so it is now No Deadline and the trailers weld first."
};

const all: Mission[] = [
  leadTime,
  reorderPolicies,
  lotSizing,
  bomExplosion,
  forecastConsumption,
  expedite,
  timeFence,
  duration,
  withPrevious,
  jobOrderMission,
  calendars,
  alternates,
  rushOrder
];

/** Every guided mission, in teaching order. */
export const missions: Mission[] = MISSION_IDS.flatMap(
  (id) => all.find((mission) => mission.id === id) ?? []
);

/** The mission with this id, or undefined. */
export function findMission(id: string): Mission | undefined {
  return missions.find((mission) => mission.id === id);
}

/**
 * A small bike shop with every part of the lab in it, for free play: a
 * two-level BOM, routings, two jobs on the floor, orders and a forecast.
 */
export const sandboxScenario: Scenario = emptyScenario(TODAY, {
  items: [
    scenarioItem({
      id: "bike",
      name: "Bike",
      replenishment: "Make",
      leadTimeDays: 7,
      onHand: 2,
      policy: { reorderingPolicy: "Demand-Based Reorder" },
      bom: [
        { itemId: "frame", quantity: 1 },
        { itemId: "wheel", quantity: 2 }
      ],
      routing: [
        hours("assemble", "Assemble", "assembly", 90, {
          laborUnit: "Minutes/Piece"
        }),
        hours("test", "Test", "assembly", 15, { laborUnit: "Minutes/Piece" })
      ]
    }),
    scenarioItem({
      id: "frame",
      name: "Frame",
      replenishment: "Make",
      leadTimeDays: 7,
      onHand: 4,
      scrapRate: 0.05,
      policy: {
        reorderingPolicy: "Demand-Based Reorder",
        demandAccumulationPeriod: 2
      },
      bom: [{ itemId: "tube", quantity: 3 }],
      routing: [
        hours("cut", "Cut", "saw", 10, {
          setupTime: 0.5,
          laborUnit: "Minutes/Piece"
        }),
        hours("weld", "Weld", "weld", 45, { laborUnit: "Minutes/Piece" }),
        hours("paint", "Paint", "paint", 20, {
          setupTime: 1,
          laborUnit: "Minutes/Piece",
          machineTime: 40,
          machineUnit: "Minutes/Piece"
        })
      ]
    }),
    scenarioItem({
      id: "wheel",
      name: "Wheel",
      leadTimeDays: 14,
      onHand: 10,
      policy: {
        reorderingPolicy: "Fixed Reorder Quantity",
        reorderPoint: 10,
        reorderQuantity: 40
      }
    }),
    scenarioItem({
      id: "tube",
      name: "Steel Tube",
      leadTimeDays: 10,
      onHand: 30,
      policy: {
        reorderingPolicy: "Maximum Quantity",
        reorderPoint: 20,
        maximumInventoryQuantity: 120,
        orderMultiple: 10
      }
    })
  ],
  processes: [
    { id: "saw", name: "Sawing", workCenterIds: ["saw-1"] },
    { id: "weld", name: "Welding", workCenterIds: ["weld-1", "weld-2"] },
    { id: "paint", name: "Painting", workCenterIds: ["paint-1"] },
    { id: "assembly", name: "Assembly", workCenterIds: ["bench-1"] }
  ],
  workCenters: [
    center("saw-1", "Saw"),
    center("weld-1", "Welder 1"),
    center("weld-2", "Welder 2"),
    center("paint-1", "Paint Booth"),
    center("bench-1", "Bench")
  ],
  salesOrders: [
    { id: "SO-1", itemId: "bike", quantity: 8, promisedDate: day(16) },
    { id: "SO-2", itemId: "bike", quantity: 12, promisedDate: day(37) }
  ],
  forecasts: [3, 4, 5, 6].map((week) => ({
    itemId: "bike",
    week,
    quantity: 5
  })),
  purchaseOrders: [
    { id: "PO-1", itemId: "wheel", quantity: 40, dueDate: day(30) }
  ],
  jobs: [
    job("J-1", "frame", {
      quantity: 6,
      deadlineType: "Hard Deadline",
      dueDate: day(4)
    }),
    job("J-2", "bike", {
      quantity: 4,
      deadlineType: "Soft Deadline",
      dueDate: day(9)
    })
  ]
});
