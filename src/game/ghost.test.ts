// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { busyShop } from "./busy-shop.ts";
import { advanceWeek, applyMove, newGame, releaseAllDue } from "./game.ts";
import { ghostWeek, scoreOf, versusLine, type WeekScore } from "./ghost.ts";
import type { GameState } from "./types.ts";

const last = (state: GameState) => state.history[state.history.length - 1]!;
const level: WeekScore = { cash: 500, onTime: 2, late: 1, cancelled: 0, madeJobs: 3 };

describe("ghostWeek", () => {
  it("is the week with every due ticket started and nothing else touched", () => {
    const monday = busyShop(7);
    const byHand = advanceWeek(releaseAllDue(monday));
    const ghost = ghostWeek(monday);
    expect(ghost.report).toEqual(last(byHand));
    expect(ghost.score).toEqual(scoreOf(last(byHand), monday, byHand));
    expect(ghost.score).toEqual({ cash: -419.2, onTime: 0, late: 0, cancelled: 0, madeJobs: 4 });
  });

  it("plays from the state it is given: a move already in it stays in the planner's week", () => {
    const monday = busyShop(7);
    const withShift = applyMove(monday, { type: "overtime", stationId: "bench", shift: "saturday" }).state;
    expect(ghostWeek(withShift).report.charges.some((charge) => charge.label.startsWith("Saturday shift"))).toBe(true);
    expect(ghostWeek(monday).report.charges.some((charge) => charge.label.startsWith("Saturday shift"))).toBe(false);
  });

  it("does not change the state it is given", () => {
    const monday = busyShop(36);
    const copy = structuredClone(monday);
    ghostWeek(monday);
    expect(monday).toEqual(copy);
  });

  it("has no week to play once the run is over", () => {
    let state = newGame(7);
    while (state.phase === "planning") state = advanceWeek(state);
    expect(() => ghostWeek(state)).toThrow("the run is over");
  });
});

describe("scoreOf", () => {
  it("counts cash as the change over the week, and orders by how they ended", () => {
    let state = releaseAllDue(newGame(7));
    for (let week = 0; week < 8 && state.phase === "planning"; week++) {
      const before = state;
      const after = advanceWeek(before);
      const report = last(after);
      const score = scoreOf(report, before, after);
      expect(score.cash).toBeCloseTo(report.cashAfter - report.cashBefore, 2);
      expect(score.onTime + score.late).toBe(report.shipped.length);
      expect(score.onTime).toBe(report.shipped.filter((order) => order.lateDays === 0).length);
      expect(score.cancelled).toBe(report.cancelled.length);
      expect(score.madeJobs).toBe(report.completed.length);
      state = after.phase === "planning" ? releaseAllDue(after) : after;
    }
    // The run reached weeks in which orders shipped, so the counts above were not all zero.
    expect(state.history.some((report) => report.shipped.length > 0)).toBe(true);
  });
});

describe("versusLine", () => {
  const cases: [keyof WeekScore, number, string, string][] = [
    ["cancelled", -1, "You kept 1 order the planner would have lost.", "You lost 1 order the planner would have kept."],
    [
      "onTime",
      2,
      "You shipped 2 more orders on time than the planner would have.",
      "The planner would have shipped 2 more orders on time."
    ],
    [
      "late",
      -1,
      "You shipped 1 fewer order late than the planner would have.",
      "The planner would have shipped 1 fewer order late."
    ],
    ["cash", 240, "You ended the week $240 ahead of the planner.", "The planner would have ended the week $240 ahead."],
    [
      "madeJobs",
      1,
      "You finished 1 more job than the planner would have.",
      "The planner would have finished 1 more job."
    ]
  ];
  it.each(cases)(
    "a better %s puts you ahead, and the same gap the other way puts you behind",
    (field, by, ahead, behind) => {
      const better = { ...level, [field]: level[field] + by };
      expect(versusLine(better, level)).toEqual({ verdict: "ahead", text: ahead });
      expect(versusLine(level, better)).toEqual({ verdict: "behind", text: behind });
    }
  );

  it("is level when nothing differs, and when cash differs by less than a dollar", () => {
    expect(versusLine(level, level)).toEqual({ verdict: "level", text: "You and the planner ended the week level." });
    expect(versusLine({ ...level, cash: 500.3 }, level).verdict).toBe("level");
  });

  it("names orders before cash: a lost order outweighs a richer week", () => {
    const richButLost = { ...level, cash: 5000, cancelled: 1 };
    expect(versusLine(richButLost, level).verdict).toBe("behind");
    expect(versusLine(richButLost, level).text).toContain("You lost 1 order");
    const moreOnTimeLessCash = { ...level, onTime: 3, cash: 100 };
    expect(versusLine(moreOnTimeLessCash, level).verdict).toBe("ahead");
  });

  it("always says one sentence", () => {
    for (const [field, by] of cases) {
      for (const pair of [
        [{ ...level, [field]: level[field] + by }, level],
        [level, { ...level, [field]: level[field] + by }]
      ] as [WeekScore, WeekScore][]) {
        const { text } = versusLine(...pair);
        expect(text.endsWith(".")).toBe(true);
        expect(text.slice(0, -1)).not.toMatch(/[.!?]/);
      }
    }
  });
});
