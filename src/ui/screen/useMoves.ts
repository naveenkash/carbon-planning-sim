// SPDX-License-Identifier: AGPL-3.0-only
import { useCallback, useEffect, useMemo, useRef } from "react";
import { type Hands, type Held, type Under } from "../../floor/Floor.tsx";
import { explainMove } from "../../game/explain.ts";
import { applyMove, placeJob, weekSchedule } from "../../game/game.ts";
import type { GameState, Move, Overtime } from "../../game/types.ts";
import { CREW, STATIONS, baseOf, type PersonId, type Place, type StationId } from "../../game/world.ts";
import { sound } from "../../sound/sound.ts";
import { CUE_OF, Step, TAB_OF, toneOf } from "./trail.ts";
import type { CustomerCalls } from "./useCustomerCalls.tsx";
import type { Game } from "./useGame.ts";
import type { PlanData } from "./usePlanData.ts";
import type { View } from "./useView.ts";

/** The player's moves while a week is planned: making one, undoing it, and every way a move starts (buttons, drags, hands on the floor). */
export function useMoves(game: Game, data: PlanData, calls: CustomerCalls, view: View) {
  const { floor, planning, setRefused, setSaved, setTrail, state, trail } = game;
  const { lanes, stationsOf } = data;
  const { ring } = calls;
  const { setDragOver, setDragging, setMenu, setPicked, setPlanTab, setSpareAsk, wholeWeek } = view;
  const stepsRef = useRef<HTMLOListElement>(null);
  const play = useCallback(
    (move: Move) => {
      if (!planning) return;
      const result = applyMove(state, move);
      if (result.refused) {
        setRefused(result.refused);
        sound.play("refuse");
        return;
      }
      sound.play(CUE_OF[move.type] ?? "drop");
      if (move.type === "decline") {
        const lost = state.orders.find((order) => order.id === move.orderId);
        if (lost) ring(lost.customer, "declined", { quantity: lost.quantity }, `${lost.id}:declined`);
      }
      const said = explainMove(state, result.state, move);
      setRefused(null);
      setTrail((old) => {
        // Pressing + or − on one number of a reorder rule several times is one change: the last press replaces
        // the one before it, so Undo takes the number back to where it started and not one unit at a time.
        const last = old.steps[old.at - 1];
        const again =
          move.type === "policy" &&
          last?.move.type === "policy" &&
          last.move.itemId === move.itemId &&
          !("reorderingPolicy" in move.change) &&
          Object.keys(last.move.change).join() === Object.keys(move.change).join();
        if (again) {
          const from = old.at >= 2 ? old.steps[old.at - 2]!.state : old.base;
          return {
            base: old.base,
            steps: [
              ...old.steps.slice(0, old.at - 1),
              { move, said: explainMove(from, result.state, move), state: result.state }
            ],
            at: old.at
          };
        }
        return {
          base: old.base,
          steps: [...old.steps.slice(0, old.at), { move, said, state: result.state }],
          at: old.at + 1
        };
      });
      setSaved({ state: result.state, view: "plan" });
      if (move.type === "assign") {
        // The rings say where: green where the person went, red at a station the move left with nobody all week.
        const staffed = (at: GameState, place: string) =>
          CREW.some((person) => (at.roster[person.id] ?? []).slice(0, 5).includes(place as Place));
        if (move.stationId) floor.current?.ping(move.stationId, "good");
        for (const place of lanes)
          if (staffed(state, place) && !staffed(result.state, place)) floor.current?.ping(place, "bad");
      } else if (said.where) floor.current?.ping(said.where, toneOf(said));
    },
    [state, planning]
  );
  /**
   * Makes several moves at one press, each from the state the one before it left.
   * Calling `play` in a loop would start every move from the same state, and only the last would stay.
   */
  const playAll = useCallback(
    (moves: Move[]) => {
      if (!planning) return;
      let at = state;
      const steps: Step[] = [];
      for (const move of moves) {
        const result = applyMove(at, move);
        if (result.refused) continue;
        steps.push({ move, said: explainMove(at, result.state, move), state: result.state });
        at = result.state;
      }
      if (steps.length === 0) return;
      sound.play("drop");
      setRefused(null);
      setTrail((old) => ({
        base: old.base,
        steps: [...old.steps.slice(0, old.at), ...steps],
        at: old.at + steps.length
      }));
      setSaved({ state: at, view: "plan" });
      for (const step of steps)
        if (step.move.type === "assign" && step.move.stationId) floor.current?.ping(step.move.stationId, "good");
    },
    [state, planning]
  );
  /**
   * Plans the week again from its Monday with these moves and no others: the planner's suggestion, taken whole.
   * Each move is a change in the list like any other, so it can be read and undone.
   */
  const planWith = useCallback(
    (moves: Move[]) => {
      if (!planning) return;
      let at = trail.base;
      const steps: Step[] = [];
      for (const move of moves) {
        const result = applyMove(at, move);
        if (result.refused) continue;
        steps.push({ move, said: explainMove(at, result.state, move), state: result.state });
        at = result.state;
      }
      sound.play("page");
      setRefused(null);
      setTrail({ base: trail.base, steps, at: steps.length });
      setSaved({ state: at, view: "plan" });
    },
    [trail.base, planning]
  );
  /** Steps back or forward through this week's moves; the table and the floor follow. */
  const goTo = useCallback(
    (to: number) => {
      if (!planning) return;
      const at = Math.min(trail.steps.length, Math.max(0, to));
      if (at === trail.at) return;
      const told = trail.steps[Math.max(at, trail.at) - 1];
      setRefused(null);
      setTrail({ ...trail, at });
      setSaved({ state: at === 0 ? trail.base : trail.steps[at - 1]!.state, view: "plan" });
      if (told?.said.where) floor.current?.ping(told.said.where, at > trail.at ? toneOf(told.said) : "plain");
    },
    [trail, planning]
  );
  const onDrop = (event: React.DragEvent, target: string) => {
    event.preventDefault();
    setDragOver(null);
    setDragging(null);
    const [type, value] = event.dataTransfer.getData("text/plain").split(":");
    if (type === "release" && value) play({ type: "release", plannedOrderId: value });
    // Dropped on the floor, a shift goes to the station under the pointer; a second machine keeps its first one's hours.
    const under = target === "floor" ? floor.current?.stationAt(event.clientX, event.clientY) : target;
    const station = under ? baseOf(under) : null;
    if (type === "shift" && value && station && (STATIONS as readonly string[]).includes(station)) {
      play({ type: "overtime", stationId: station, shift: value as Overtime });
    }
  };
  const drag = (kind: "release" | "shift", value: string) => ({
    draggable: true,
    onDragStart: (event: React.DragEvent) => {
      event.dataTransfer.setData("text/plain", `${kind}:${value}`);
      event.dataTransfer.effectAllowed = "move";
      setDragging(kind);
    },
    onDragEnd: () => {
      setDragging(null);
      setDragOver(null);
    }
  });
  /**
   * A job dropped on another takes the place just before it, or just after it when it was ahead. Carbon looks at
   * priority only between jobs with the same deadline type and due date, so a drop anywhere else is refused with the reason.
   */
  const jobDrop = (movingId: string, targetId: string) => placeJob(state, movingId, targetId);
  /** Returns true when the job moved. */
  const dropJob = (movingId: string, targetId: string): boolean => {
    const result = jobDrop(movingId, targetId);
    if (!result) return false;
    if ("refused" in result) {
      setRefused(result.refused);
      return false;
    }
    if (result.moves.length === 1) play(result.moves[0]!);
    else if (result.moves.length > 1) playAll(result.moves);
    return true;
  };
  /** The person a figure on the floor is: the one picked up is the one who moves. */
  const personAt = (who: string, place: string) =>
    CREW.find((person) => person.name === who && (state.roster[person.id]?.[0] ?? null) === place) ?? null;
  const handMove = (held: Held, under: Under | null): Move | null => {
    if (held.type !== "person" || under?.type !== "station" || under.place === held.place) return null;
    const person = personAt(held.who, held.place);
    return person ? { type: "assign", personId: person.id, day: "week", stationId: under.place as Place } : null;
  };
  /** The player's hands on the floor: people go to stations, a cart goes ahead of or behind another. */
  const hands: Hands = {
    grab: (held) => {
      const can = planning && (held.type === "cart" || personAt(held.who, held.place) !== null);
      if (can) sound.play("pick");
      return can;
    },
    over: (held, under) => {
      if (held.type === "cart") {
        const result = under?.type === "cart" ? jobDrop(held.jobId, under.jobId) : null;
        return result ? !("refused" in result) : null;
      }
      const move = handMove(held, under);
      return move ? !applyMove(state, move).refused : null;
    },
    drop: (held, under) => {
      if (held.type === "cart") {
        const moved = under?.type === "cart" ? dropJob(held.jobId, under.jobId) : false;
        if (!moved) sound.play(under?.type === "cart" ? "refuse" : "drop");
        return moved;
      }
      const move = handMove(held, under);
      if (!move) {
        sound.play("drop");
        return false;
      }
      const blocked = applyMove(state, move).refused;
      play(move);
      return !blocked;
    },
    pick: (under) => {
      if (under.type === "spare") {
        setPlanTab("people");
        setSpareAsk((count) => count + 1);
      } else if (under.type === "cart") {
        setPlanTab("jobs");
        for (const place of stationsOf(under.jobId)) floor.current?.ping(place);
      } else if (under.type === "person") setPlanTab("people");
      else floor.current?.focus(under.place);
    }
  };
  const setShift = (stationId: StationId, shift: Overtime | null) => {
    setMenu(null);
    if ((state.overtime[stationId] ?? null) !== shift) play({ type: "overtime", stationId, shift });
  };
  const assign = (personId: PersonId, day: number, stationId: Place | null) => {
    setPicked(null);
    const current = state.roster[personId] ?? [];
    const same = wholeWeek ? current.every((at) => at === stationId) : current[day] === stationId;
    if (!same) play({ type: "assign", personId, day: wholeWeek ? "week" : day, stationId });
  };
  // The row a move changed is brought into view, so its glow is seen.
  useEffect(() => {
    const row = document.querySelector<HTMLElement>(".rail:not([inert]) .fresh");
    const list = row?.closest<HTMLElement>(".rail-body");
    // Only the list scrolls: scrollIntoView would also move the page under the floor.
    if (row && list)
      list.scrollTo({ top: row.offsetTop - (list.clientHeight - row.offsetHeight) / 2, behavior: "smooth" });
  }, [trail.at]);
  // The history strip keeps the change being read in view when the strip is longer than the panel.
  useEffect(() => {
    const strip = stepsRef.current;
    const at = strip?.querySelector<HTMLElement>(".at");
    if (strip && at)
      strip.scrollTo({ left: at.offsetLeft - (strip.clientWidth - at.offsetWidth) / 2, behavior: "smooth" });
  }, [trail.at, trail.steps.length]);
  const step = trail.at > 0 ? trail.steps[trail.at - 1]! : null;
  const fresh = new Set(planning && step ? step.said.touched : []);
  const glow = (id: string) => (fresh.has(id) ? "fresh" : "");
  // Where each job stood in the queue before the last change, to show what the change moved.
  const placeBefore = useMemo(() => {
    if (!planning || trail.at === 0) return null;
    const earlier = trail.at === 1 ? trail.base : trail.steps[trail.at - 2]!.state;
    return new Map(weekSchedule(earlier).jobs.map((job, index) => [job.jobId, index + 1]));
  }, [planning, trail]);
  // The Plan page the last change shows up on: a released MAKE ticket is now a row on Jobs.
  const stepTab = step
    ? step.move.type === "release"
      ? step.said.verb === "Started"
        ? "jobs"
        : null
      : (TAB_OF[step.move.type] ?? null)
    : null;
  // The first-week tour: which step shows, and whether the player has done what it asks.
  const applied = trail.steps.slice(0, trail.at);

  return {
    applied,
    assign,
    drag,
    dropJob,
    glow,
    goTo,
    hands,
    onDrop,
    placeBefore,
    planWith,
    play,
    playAll,
    setShift,
    step,
    stepTab,
    stepsRef
  };
}

export type Moves = ReturnType<typeof useMoves>;
