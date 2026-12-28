// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { describe, expect, it } from "vitest";
import {
  findMission,
  MISSION_IDS,
  type Mission,
  missions,
  sandboxScenario
} from "./missions.ts";
import { planScenario } from "./plan.ts";
import type { Scenario } from "./scenario.ts";
import { scheduleScenario } from "./schedule.ts";

const judge = (mission: Mission, scenario: Scenario) =>
  mission.goal({
    scenario,
    plan: planScenario(scenario),
    schedule: scheduleScenario(scenario)
  });

describe.each(missions.map((mission) => [mission.id, mission] as const))(
  "mission %s",
  (_id, mission) => {
    it("starts unsolved and says what is wrong", () => {
      const goal = judge(mission, mission.scenario);
      expect(goal.met).toBe(false);
      expect(goal.status).not.toBe("");
    });

    it("is solved by its own answer", () => {
      const goal = judge(mission, mission.answer(mission.scenario));
      expect(goal).toMatchObject({ met: true });
    });

    it("stays solved when the answer is applied twice", () => {
      const once = mission.answer(mission.scenario);
      expect(judge(mission, mission.answer(once)).met).toBe(true);
    });

    it("does not change the starting scenario when answered", () => {
      const before = JSON.stringify(mission.scenario);
      mission.answer(mission.scenario);
      expect(JSON.stringify(mission.scenario)).toBe(before);
    });
  }
);

describe("missions", () => {
  it("has one mission for every mission id, in that order", () => {
    expect(missions.map((mission) => mission.id)).toEqual([...MISSION_IDS]);
  });

  it("the sandbox places every operation and plans every item", () => {
    const schedule = scheduleScenario(sandboxScenario);
    expect(schedule.operations.length).toBeGreaterThan(0);
    expect(
      schedule.operations.filter((operation) => operation.start === null)
    ).toEqual([]);
    const plan = planScenario(sandboxScenario);
    expect(plan.items.map((item) => item.itemId).sort()).toEqual(
      sandboxScenario.items.map((item) => item.id).sort()
    );
    expect(plan.cycleItemIds).toEqual([]);
  });

  it("are found by id, and an unknown id finds none", () => {
    expect(findMission("lead-time")?.id).toBe("lead-time");
    expect(findMission("no-such-mission")).toBeUndefined();
  });

  it("the time fence mission is not solved by moving the order", () => {
    const mission = findMission("time-fence")!;
    const moved = {
      ...mission.scenario,
      salesOrders: mission.scenario.salesOrders.map((line) => ({
        ...line,
        promisedDate: "2027-02-20"
      }))
    };
    expect(judge(mission, moved).met).toBe(false);
  });

  it("the rush order mission is not solved by releasing alone", () => {
    const mission = findMission("rush-order")!;
    const order = planScenario(mission.scenario).items.find(
      (item) => item.itemId === "trailer"
    )!.plannedOrders[0]!;
    const released = {
      ...mission.scenario,
      jobs: [
        ...mission.scenario.jobs,
        {
          id: "J-2",
          itemId: "trailer",
          quantity: order.quantity,
          dueDate: order.dueDate,
          deadlineType: "Hard Deadline" as const,
          priority: 1
        }
      ]
    };
    const goal = judge(mission, released);
    expect(goal.met).toBe(false);
    expect(goal.status).toContain("J-2");
  });
});
