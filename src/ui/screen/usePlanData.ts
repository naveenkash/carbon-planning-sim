// SPDX-License-Identifier: AGPL-3.0-only
import { useEffect, useMemo, useRef } from "react";
import { type Queued } from "../../floor/Floor.tsx";
import { addDays, dayLabel } from "../../game/dates.ts";
import { stationCapacity } from "../../game/explain.ts";
import { currentPlan, plannedCharges, weekSchedule } from "../../game/game.ts";
import { orderIdsOf, ticketsFor } from "../../game/pegging.ts";
import { stockLines } from "../../game/stock.ts";
import { PERSON_NAME, STATIONS, STATION_NAME, baseOf, isSecond, secondOf, type Place } from "../../game/world.ts";
import type { Game } from "./useGame.ts";

/** What the week being planned holds, worked out from the game's state: Carbon's plan and schedule, stock, tickets, and each station's hours. */
export function usePlanData(game: Game) {
  const { floor, planning, playing, state } = game;
  const plan = useMemo(() => currentPlan(state), [state]);
  const schedule = useMemo(() => weekSchedule(state), [state]);
  const queue = schedule.jobs.map((job) => job.jobId);
  const today = state.scenario.today;
  const lastDay = addDays(today, 6);
  const suggestions = plan.items
    .flatMap((item) => item.plannedOrders)
    .sort((a, b) => a.releaseDate.localeCompare(b.releaseDate) || a.id.localeCompare(b.id));
  // Everything due for release this week, then a look at what comes next.
  const dueNow = suggestions.filter((order) => order.releaseDate <= lastDay);
  const shown = [...dueNow, ...suggestions.slice(dueNow.length, dueNow.length + 3)];
  const itemName = (id: string) => state.scenario.items.find((i) => i.id === id)?.name ?? id;
  const stock = useMemo(() => stockLines(state, plan), [state, plan]);
  // What each ticket is for, and the pair the pointer is on: a ticket lights its orders, an order its tickets.
  const pegs = useMemo(() => ticketsFor(state, plan), [state, plan]);
  const ticketsOf = (orderId: string) =>
    suggestions.filter((ticket) => orderIdsOf(pegs.get(ticket.id) ?? []).includes(orderId));
  const fees = plannedCharges(state).reduce((sum, charge) => sum + charge.amount, 0);
  const lateOrders = state.orders.filter((order) => order.promisedDate < today).length;
  // While the week is planned, the floor shows every job at the station it will start on.
  const queued = useMemo<Queued[] | null>(() => {
    if (!planning) return null;
    return schedule.jobs.flatMap((placed) => {
      const job = state.scenario.jobs.find((j) => j.id === placed.jobId);
      const first = schedule.operations
        .filter((op) => op.jobId === placed.jobId && op.start !== null && op.workCenterId)
        .sort((a, b) => (a.start ?? 0) - (b.start ?? 0))[0];
      return job && first?.workCenterId ? [{ jobId: job.id, itemId: job.itemId, stationId: first.workCenterId }] : [];
    });
  }, [planning, schedule, state.scenario.jobs]);
  /** The stations a job's steps are at, in the week's schedule. */
  const stationsOf = (jobId: string) => [
    ...new Set(schedule.operations.filter((op) => op.jobId === jobId).map((op) => op.workCenterId ?? op.processId))
  ];
  const capacity = useMemo(() => stationCapacity(state), [state]);
  // While a week plays, the floor and the timeline show that week's machines, not next week's.
  const shownSecond = playing
    ? ((Object.keys(playing.crew).find(isSecond) as Place | undefined) ?? null) &&
      baseOf(Object.keys(playing.crew).find(isSecond)!)
    : (state.secondMachine ?? null);
  const lanes: string[] = shownSecond ? [...STATIONS, secondOf(shownSecond)] : [...STATIONS];
  // A machine that was just added is behind the panels from the usual view, so the camera goes to it.
  const hadSecond = useRef(state.secondMachine ?? null);
  useEffect(() => {
    const at = state.secondMachine ?? null;
    if (at && at !== hadSecond.current && !playing) floor.current?.focus(secondOf(at));
    hadSecond.current = at;
  }, [state.secondMachine, playing]);
  const floorCrew = useMemo(
    () => Object.fromEntries(capacity.map((row) => [row.stationId, row.crew[0] ?? []])),
    [capacity]
  );
  /** Stations with a weekday nobody is assigned to. */
  const shortOfCrew = capacity
    .filter((row) => row.crew.slice(0, 5).some((crewNames) => crewNames.length === 0))
    .map((row) => row.stationId);
  /** Hours a station has somebody at it in the week being planned. */
  const openHours = (stationId: string) => Math.round(capacity.find((row) => row.stationId === stationId)?.hours ?? 0);
  /** True on a day of this week (0 is Monday) that a broken station is still down. */
  const brokenOn = (place: string, day: number) =>
    state.chaos?.type === "machine-down" &&
    state.chaos.stationId === baseOf(place) &&
    !isSecond(place) &&
    day < state.chaos.days;
  const chaosText = (() => {
    const chaos = state.chaos;
    if (!chaos) return null;
    if (chaos.type === "machine-down") {
      return `The ${STATION_NAME[chaos.stationId]} is broken until ${dayLabel(addDays(today, chaos.days))}. Jobs that need it wait.`;
    }
    if (chaos.type === "supplier-slip") {
      return `Your supplier is late: ${chaos.poId} (${itemName(chaos.itemId)}) slips ${chaos.days} days.`;
    }
    if (chaos.type === "out-sick") {
      const last = dayLabel(addDays(today, chaos.days - 1)).slice(0, 3);
      return `${PERSON_NAME[chaos.personId]} is out sick ${chaos.days === 1 ? "on Monday" : `Monday to ${last}`}. Their station stands empty unless you move someone trained on it.`;
    }
    const rushed = state.orders.find((order) => order.id === chaos.orderId);
    return `A rush order came in: ${rushed?.customer ?? chaos.orderId} wants ${rushed ? `${rushed.quantity} bikes` : "its bikes"} this Friday, and pays more for it.`;
  })();
  const firstMake = dueNow.find((order) => order.type === "Make")?.id ?? null;
  const firstBuy = dueNow.find((order) => order.type === "Buy")?.id ?? null;

  return {
    brokenOn,
    capacity,
    chaosText,
    dueNow,
    fees,
    firstBuy,
    firstMake,
    floorCrew,
    itemName,
    lanes,
    lastDay,
    lateOrders,
    openHours,
    pegs,
    plan,
    queue,
    queued,
    schedule,
    shortOfCrew,
    shown,
    shownSecond,
    stationsOf,
    stock,
    suggestions,
    ticketsOf,
    today
  };
}

export type PlanData = ReturnType<typeof usePlanData>;
