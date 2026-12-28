// SPDX-License-Identifier: AGPL-3.0-only
import { useMemo } from "react";
import { stationLoads } from "../../floor/story.ts";
import { weekVerdict } from "../../floor/verdict.ts";
import { customerCard, moodOf, says } from "../../game/customers.ts";
import { dayLabel } from "../../game/dates.ts";
import { scoreOf, versusLine } from "../../game/ghost.ts";
import type { GameState } from "../../game/types.ts";
import { CustomerFace } from "../week/Customers.tsx";
import { WORST_FIRST } from "./constants.ts";
import { start } from "./storage.ts";
import type { Game } from "./useGame.ts";
import type { PlanData } from "./usePlanData.ts";
import type { View } from "./useView.ts";

/** What a finished week says: the paper, the verdict, the planner's score beside yours, and starting a new run. */
export function useResult(game: Game, data: PlanData, view: View) {
  const { floor, report, saved, setMonday, setPlaying, setRefused, setSaved, setTrail, state } = game;
  const { itemName, lateOrders } = data;
  const { setAsking } = view;
  /** The week against the planner's, and what the paper prints about it. */
  const versus = useMemo(
    () =>
      report && saved.ghost
        ? versusLine(
            scoreOf(report, { cash: report.cashBefore } as GameState, { cash: report.cashAfter } as GameState),
            saved.ghost
          )
        : null,
    [report, saved.ghost]
  );
  const paperFacts = report
    ? [
        {
          label: "Shipped on time",
          value: String(report.shipped.filter((order) => order.lateDays === 0).length),
          tone: report.shipped.some((order) => order.lateDays === 0) ? ("good" as const) : undefined
        },
        {
          label: "Shipped late",
          value: String(report.shipped.filter((order) => order.lateDays > 0).length),
          tone: report.shipped.some((order) => order.lateDays > 0) ? ("bad" as const) : undefined
        },
        { label: "Jobs finished", value: String(report.completed.length) },
        ...(report.cancelled.length > 0
          ? [{ label: "Orders lost", value: String(report.cancelled.length), tone: "bad" as const }]
          : [])
      ]
    : [];
  const paperQuotes = report
    ? [
        ...report.cancelled.map((order) => ({ name: order.customer, event: "cancelled" as const, detail: {} })),
        ...report.shipped.map((order) => ({
          name: order.customer,
          event: order.lateDays > 0 ? ("late" as const) : ("shipped" as const),
          detail: {
            quantity: order.quantity,
            item: itemName(order.itemId),
            day: dayLabel(order.day),
            lateDays: order.lateDays
          }
        }))
      ]
        // each customer speaks once, about the worst thing that happened to them: a cancelled order, then a late one
        .sort((a, b) => WORST_FIRST.indexOf(a.event) - WORST_FIRST.indexOf(b.event))
        .filter((said, i, all) => all.findIndex((other) => other.name === said.name) === i)
        .slice(0, 3)
        .map((said) => {
          const card = customerCard(said.name);
          return {
            name: said.name,
            line: says(said.name, said.event, said.detail),
            tone: said.event === "shipped" ? ("good" as const) : ("bad" as const),
            face: <CustomerFace card={card} mood={moodOf(state, said.name)} size={30} />
          };
        })
    : [];
  const newRun = (seed: number) => {
    const fresh = start(seed);
    setAsking(false);
    setPlaying(null);
    setRefused(null);
    setSaved(fresh);
    setMonday(fresh.state);
    setTrail({ base: fresh.state, steps: [], at: 0 });
    floor.current?.home();
  };
  const loads = useMemo(() => (report ? stationLoads(report) : []), [report]);
  const busiest = loads.reduce((top, row) => (row.share > top.share ? row : top), {
    stationId: "",
    open: 0,
    busy: 0,
    share: 0
  });
  const verdict = useMemo(
    () => (report ? weekVerdict(report, saved.left ?? 0, state.phase === "over", lateOrders, itemName) : []),
    [report, saved.left, state.phase, lateOrders, state.scenario.items]
  );

  return { busiest, loads, newRun, paperFacts, paperQuotes, verdict, versus };
}

export type Result = ReturnType<typeof useResult>;
