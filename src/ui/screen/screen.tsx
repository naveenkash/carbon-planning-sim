// SPDX-License-Identifier: AGPL-3.0-only
import { createContext, useContext } from "react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { BayStock } from "../../floor/bays.ts";
import { type FloorHandle, type Hands, type Held, type Queued, type Under } from "../../floor/Floor.tsx";
import { playRange } from "../../floor/playback.ts";
import {
  stationLoads,
  stationsAt,
  timeAxis,
  type Beat,
  type Midweek,
  type StationNow,
  weekStory
} from "../../floor/story.ts";
import { weekVerdict } from "../../floor/verdict.ts";
import { customerCard, moodOf, says, type CustomerEvent } from "../../game/customers.ts";
import { addDays, dayLabel, msToDay } from "../../game/dates.ts";
import { score, stars } from "../../game/economy.ts";
import { explainMove, stationCapacity } from "../../game/explain.ts";
import { advanceWeek, applyMove, currentPlan, placeJob, plannedCharges, weekSchedule } from "../../game/game.ts";
import { ghostWeek, scoreOf, versusLine } from "../../game/ghost.ts";
import { stopTheClock, type MidweekMove } from "../../game/midweek.ts";
import { jobIdsForItem, orderIdsOf, ticketsFor } from "../../game/pegging.ts";
import { product, stockLines } from "../../game/stock.ts";
import type { GameState, Move, Overtime, WeekReport } from "../../game/types.ts";
import {
  CREW,
  PERSON_NAME,
  RULES_VERSION,
  RUN_WEEKS,
  SELLABLE,
  STATIONS,
  STATION_NAME,
  baseOf,
  isSecond,
  placeName,
  secondOf,
  type PersonId,
  type Place,
  type SellableId,
  type StationId
} from "../../game/world.ts";
import { sound } from "../../sound/sound.ts";
import { flyCoins } from "../common/coins.ts";
import { clockOf } from "../common/format.ts";
import { JOB_COLORS } from "../common/stations.ts";
import { COACH } from "../dialogs/Coach.tsx";
import { CustomerCall, CustomerFace } from "../week/Customers.tsx";
import { CLOCK_STOPS } from "../week/StopClock.tsx";
import { COACH_AT, WORST_FIRST } from "./constants.ts";
import {
  GUIDED_KEY,
  MONDAY_KEY,
  SAVE_KEY,
  Saved,
  load,
  loadMonday,
  randomSeed,
  seedFromUrl,
  start
} from "./storage.ts";
import { CUE_OF, Dragging, Step, TAB_OF, Trail, toneOf } from "./trail.ts";

/** Everything the screen knows and can do. One place holds it; each part of the screen reads what it needs. */
export function useScreenState() {
  const [saved, setSaved] = useState<Saved>(() => load() ?? start(seedFromUrl() ?? randomSeed()));
  const [trail, setTrail] = useState<Trail>(() => ({ base: saved.state, steps: [], at: 0 }));
  const stepsRef = useRef<HTMLOListElement>(null);
  const [playing, setPlaying] = useState<WeekReport | null>(null);
  // While a week plays, the table still shows the Monday it started from.
  const [before, setBefore] = useState<GameState | null>(null);
  const state = playing && before ? before : saved.state;
  const [speed, setSpeed] = useState(1);
  const [paused, setPaused] = useState(false);
  const [scrubbing, setScrubbing] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  const [dragging, setDragging] = useState<Dragging>(null);
  const [dragOver, setDragOver] = useState<string | null>(null);
  const [panels, setPanels] = useState(true);
  const [asking, setAsking] = useState(false);
  const [words, setWords] = useState(false);
  /** The station an overtime token is being dragged over on the floor. */
  const shiftOver = useRef<string | null>(null);
  // The product page stays on its last product while it eases out.
  const [shownProduct, setShownProduct] = useState<SellableId>("city-bike");
  const [productOpen, setProductOpen] = useState(false);
  const openProduct = (id: SellableId) => {
    setShownProduct(id);
    setProductOpen(true);
  };
  const [seen, setSeen] = useState(0);
  // What every station is doing at the instant on screen, while a week plays.
  const [status, setStatus] = useState<{ t: number; stations: Record<string, StationNow> } | null>(null);
  // The station whose hours are being chosen, and the step of the first-run guide.
  const [menu, setMenu] = useState<StationId | null>(null);
  // The Plan panel has one page for each of Carbon's planning screens.
  const [planTab, setPlanTab] = useState<"materials" | "stock" | "jobs" | "people">("materials");
  /** The job whose deadline controls are open. */
  const [jobOpen, setJobOpen] = useState<string | null>(null);
  const [picked, setPicked] = useState<{ personId: PersonId; day: number } | null>(null);
  const [wholeWeek, setWholeWeek] = useState(false);
  /** The change panel lists a few effects and keeps the rest behind a button, so it does not cover the floor. */
  const [allEffects, setAllEffects] = useState(false);
  useEffect(() => setAllEffects(false), [trail.at]);
  /** Stops of the clock left this week, and whether it is stopped now. */
  const [stops, setStops] = useState(CLOCK_STOPS);
  const [stopped, setStopped] = useState(false);
  /** A customer on the phone: one line, said once. */
  const [call, setCall] = useState<{ key: string; name: string; line: string; tone: "good" | "bad" | "plain" } | null>(
    null
  );
  const ring = useCallback((name: string, event: CustomerEvent, detail: Parameters<typeof says>[2], key: string) => {
    setCall({
      key,
      name,
      line: says(name, event, detail),
      tone: event === "shipped" ? "good" : event === "order" ? "plain" : "bad"
    });
    sound.play("bell");
  }, []);
  const [monday, setMondayState] = useState<GameState | null>(loadMonday);
  const setMonday = (at: GameState) => {
    setMondayState(at);
    try {
      localStorage.setItem(MONDAY_KEY, JSON.stringify(at));
    } catch {
      // Without it the planner's week is played from the week as it stands at Run.
    }
  };
  /** What the last stop of the clock changed, shown for a moment as the week plays on. */
  const [stopSaid, setStopSaid] = useState<{ title: string; effect: string; tone: "good" | "bad" | "plain" } | null>(
    null
  );
  useEffect(() => {
    if (!stopSaid) return;
    const timer = setTimeout(() => setStopSaid(null), 9000);
    return () => clearTimeout(timer);
  }, [stopSaid]);
  const [muted, setMuted] = useState(sound.muted);
  // A browser lets a page make sound only after the player has touched it.
  useEffect(() => {
    const unlock = () => sound.unlock();
    window.addEventListener("pointerdown", unlock);
    window.addEventListener("keydown", unlock);
    return () => {
      window.removeEventListener("pointerdown", unlock);
      window.removeEventListener("keydown", unlock);
    };
  }, []);
  /** Counts clicks on the empty spare bay; each one opens the second machine's choices. */
  const [spareAsk, setSpareAsk] = useState(0);
  const [guide, setGuide] = useState<number | null>(() => {
    try {
      return localStorage.getItem(GUIDED_KEY) ? null : 0;
    } catch {
      return null;
    }
  });
  const closeGuide = () => {
    setGuide(null);
    try {
      localStorage.setItem(GUIDED_KEY, "1");
    } catch {
      // Without a store the guide only shows again next time.
    }
  };
  const floor = useRef<FloorHandle>(null);
  const wasInWarehouse = useRef(false);
  const clock = useRef<HTMLSpanElement>(null);
  const progress = useRef<HTMLElement>(null);
  const thumb = useRef<HTMLElement>(null);
  const now = useRef(0);
  const pendingSeek = useRef<number | null>(null);

  useEffect(() => {
    try {
      localStorage.setItem(SAVE_KEY, JSON.stringify({ ...saved, rules: RULES_VERSION }));
    } catch {
      // A full or blocked store only costs the resume; the run goes on.
    }
  }, [saved]);

  const report = state.history.at(-1) ?? null;
  const planning = saved.view === "plan" && state.phase === "planning" && !playing;
  const debrief = saved.view === "debrief" && !playing && report !== null;
  const mode = playing ? "play" : debrief ? "debrief" : "plan";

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
  const page = useMemo(() => product(state, shownProduct), [state, shownProduct]);
  // The warehouse holds what the plan starts the week with; while a week plays, carts use that floor.
  const shelf = useMemo(
    () =>
      planning
        ? stock.map((line): BayStock => ({
            itemId: line.itemId,
            onHand: line.onHand,
            tone: line.short > 0 ? "short" : line.suggested > 0 ? "wanted" : "ok"
          }))
        : null,
    [planning, stock]
  );
  const inWarehouse = planning && planTab === "stock";
  // The bay under the pointer and its row on the Stock page light up together, whichever is pointed at.
  const [bayOver, setBayOver] = useState<string | null>(null);
  // The item whose tickets the Stock page sent the player to: they are ringed for a moment.
  const [pointItem, setPointItem] = useState<string | null>(null);
  // What each ticket is for, and the pair the pointer is on: a ticket lights its orders, an order its tickets.
  const pegs = useMemo(() => ticketsFor(state, plan), [state, plan]);
  const [linked, setLinked] = useState<{ orders: string[]; ticket: string | null; itemId?: string } | null>(null);
  /** The jobs that make what the order under the pointer is for. */
  const linkedJobs = useMemo(() => (linked?.itemId ? jobIdsForItem(state, linked.itemId) : []), [linked, state]);
  const [jobDrag, setJobDrag] = useState<string | null>(null);
  const [jobOver, setJobOver] = useState<string | null>(null);
  /** The day of the crew plan a clicked day bar points at, for a moment. */
  const [dayHot, setDayHot] = useState<{ place: string; day: number } | null>(null);
  useEffect(() => {
    if (!dayHot) return;
    const timer = setTimeout(() => setDayHot(null), 2400);
    return () => clearTimeout(timer);
  }, [dayHot]);
  const ticketsOf = (orderId: string) =>
    suggestions.filter((ticket) => orderIdsOf(pegs.get(ticket.id) ?? []).includes(orderId));
  useEffect(() => {
    if (!pointItem) return;
    document.querySelector(".ticket.point")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    const timer = window.setTimeout(() => setPointItem(null), 4000);
    return () => window.clearTimeout(timer);
  }, [pointItem]);
  const [rowOver, setRowOver] = useState<string | null>(null);
  const onBay = useCallback((itemId: string | null) => setBayOver(itemId), []);
  const onBayClick = useCallback((itemId: string) => {
    setPlanTab("stock");
    if ((SELLABLE as readonly string[]).includes(itemId)) openProduct(itemId as SellableId);
  }, []);
  useEffect(() => {
    if (bayOver && inWarehouse)
      document.querySelector(`[data-bay="${bayOver}"]`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [bayOver, inWarehouse]);
  useEffect(() => {
    // Opening Stock walks the camera to the warehouse; leaving it gives the whole floor back.
    if (inWarehouse) floor.current?.warehouse();
    else if (wasInWarehouse.current) floor.current?.home();
    wasInWarehouse.current = inWarehouse;
  }, [inWarehouse]);
  const fees = plannedCharges(state).reduce((sum, charge) => sum + charge.amount, 0);
  const lateOrders = state.orders.filter((order) => order.promisedDate < today).length;
  const range = useMemo(() => (playing ? playRange(playing) : null), [playing]);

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

  // The week told as it happens: while it plays, and afterwards in full.
  const told = playing ?? (debrief ? report : null);
  const names = state.scenario.items;
  const beats = useMemo<Beat[]>(
    () => (told ? weekStory(told, (id) => names.find((item) => item.id === id)?.name ?? id, saved.midweek) : []),
    [told, names, saved.midweek]
  );
  const axis = useMemo(() => (playing ? timeAxis(playing) : null), [playing]);
  const live = useRef({ beats, seen: 0, report: playing, key: "", axis });
  live.current.axis = axis;
  live.current.beats = beats;
  live.current.report = playing;
  const reached = playing ? Math.min(seen, beats.length) : beats.length;
  const latest = playing && reached > 0 ? beats[reached - 1]! : null;
  /** The banner on the floor: everything that happened at the latest place in the same instant, as one line. */
  const banner = useMemo(() => {
    if (!latest?.where) return null;
    const together = beats
      .slice(0, reached)
      .filter((beat) => beat.at === latest.at && beat.where === latest.where && !beat.minor);
    if (together.length < 2) return { title: latest.title, amount: latest.amount, tone: latest.tone };
    const shipped = together.every((beat) => beat.title.startsWith("Shipped to"));
    const late = together.filter((beat) => beat.tone === "bad").length;
    return {
      title: shipped
        ? `${together.length} orders shipped${late > 0 ? `, ${late} late` : ", all on time"}`
        : `${latest.title} and ${together.length - 1} more`,
      amount: together.reduce((sum, beat) => sum + beat.amount, 0),
      tone: late > 0 ? ("bad" as const) : latest.tone
    };
  }, [beats, reached, latest]);
  const cash = playing
    ? playing.cashBefore + beats.slice(0, reached).reduce((sum, beat) => sum + beat.amount, 0)
    : state.cash;

  const watch = (week: WeekReport, from: number | null = null) => {
    pendingSeek.current = from;
    live.current.seen = 0;
    setSeen(0);
    setPaused(false);
    setPlaying(week);
  };
  useEffect(() => {
    if (playing && pendingSeek.current !== null) floor.current?.seek(pendingSeek.current);
    pendingSeek.current = null;
  }, [playing]);

  const run = () => {
    if (!planning) return;
    const next = advanceWeek(state);
    const ran = next.history.at(-1);
    if (!ran) return;
    setRefused(null);
    setBefore(state);
    setStops(CLOCK_STOPS);
    setStopped(false);
    // What was open for editing belongs to the week that is now running.
    setJobOpen(null);
    setPicked(null);
    sound.play("start");
    // The planner plays the same week from the same Monday, pressing every ticket on its day and nothing else.
    const from =
      monday && monday.seed === state.seed && monday.week === state.week && monday.phase === "planning"
        ? monday
        : trail.base;
    const ghost = from.phase === "planning" && from.week === state.week ? ghostWeek(from).score : undefined;
    setSaved({ state: next, view: "debrief", left: dueNow.length, ghost });
    setTrail({ base: next, steps: [], at: 0 });
    floor.current?.home();
    watch(ran);
  };

  /** The week being watched can be changed only when its Monday is still known. */
  const canStop = playing !== null && before !== null && before.scenario.today === playing.startDay && stops > 0;
  /** One change with the clock stopped: the week is planned again with it, and plays on from the same instant. */
  const useStop = (move: MidweekMove): string | null => {
    if (!playing || !before || !status) return "The week is not playing.";
    const result = stopTheClock(before, status.t, move);
    if (result.refused) {
      sound.play("refuse");
      return result.refused;
    }
    const ran = result.state.history.at(-1);
    if (!ran) return "The week could not be planned again.";
    setBefore(result.weekStart);
    const logged: Midweek =
      move.type === "assign"
        ? {
            at: status.t,
            title: `${PERSON_NAME[move.personId]} is sent ${move.stationId ? `to the ${placeName(move.stationId)}` : "off the floor"}`,
            where: move.stationId
          }
        : {
            at: status.t,
            charge:
              move.type === "saturday"
                ? `Saturday shift, ${STATION_NAME[move.stationId]}`
                : `Sooner delivery of ${move.poId}`
          };
    setSaved({
      state: result.state,
      view: "debrief",
      left: saved.left,
      ghost: saved.ghost,
      midweek: [...(saved.midweek ?? []), logged]
    });
    setTrail({ base: result.state, steps: [], at: 0 });
    setStops((left) => left - 1);
    setStopped(false);
    sound.play("start");
    // What the change did to the week, in the two numbers that matter: jobs finished and orders shipped.
    const tomorrow = dayLabel(addDays(msToDay(status.t), 1)).slice(0, 3);
    const title =
      move.type === "assign"
        ? `${PERSON_NAME[move.personId]} is ${move.stationId ? `at the ${placeName(move.stationId)}` : "off the floor"} from ${tomorrow}`
        : move.type === "saturday"
          ? `The ${STATION_NAME[move.stationId]} works this Saturday`
          : "The truck comes sooner";
    const count = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;
    const parts = [
      ran.completed.length !== playing.completed.length
        ? `${count(ran.completed.length, "job")} finish this week, not ${playing.completed.length}`
        : null,
      ran.shipped.length !== playing.shipped.length
        ? `${count(ran.shipped.length, "order")} ship, not ${playing.shipped.length}`
        : null
    ].filter(Boolean);
    const gain = ran.completed.length - playing.completed.length + (ran.shipped.length - playing.shipped.length);
    setStopSaid({
      title,
      effect:
        parts.length > 0 ? `${parts.join(". ")}.` : "The same jobs finish this week. Watch the lanes for what moved.",
      tone: gain > 0 ? "good" : gain < 0 ? "bad" : "plain"
    });
    watch(ran, status.t);
    const where = move.type === "assign" ? move.stationId : move.type === "saturday" ? move.stationId : "dock";
    if (where) floor.current?.ping(where, "good");
    return null;
  };

  const over = state.phase === "over";
  // A new week opens with a call from whoever just ordered.
  const called = useRef("");
  useEffect(() => {
    if (!planning) return;
    const fresh = state.orders.find((order) => state.newOrderIds.includes(order.id));
    const key = `${state.seed}:${state.week}`;
    if (!fresh || called.current === key) return;
    called.current = key;
    ring(
      fresh.customer,
      "order",
      { quantity: fresh.quantity, item: itemName(fresh.itemId), day: dayLabel(fresh.promisedDate) },
      `${fresh.id}:new`
    );
  }, [planning, state.week, state.seed]);
  const callCard = call && (
    <CustomerCall
      key={call.key}
      card={customerCard(call.name)}
      mood={moodOf(state, call.name)}
      line={call.line}
      tone={call.tone}
      onDone={() => setCall((current) => (current?.key === call.key ? null : current))}
    />
  );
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

  /** The stations a job's steps are at, in the week's schedule. */
  const stationsOf = (jobId: string) => [
    ...new Set(schedule.operations.filter((op) => op.jobId === jobId).map((op) => op.workCenterId ?? op.processId))
  ];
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

  /** Who a figure on the floor is: the people there on Monday, the last of them first, as the floor picks them up. */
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
  const assign = (personId: PersonId, day: number, stationId: Place | null) => {
    setPicked(null);
    const current = state.roster[personId] ?? [];
    const same = wholeWeek ? current.every((at) => at === stationId) : current[day] === stationId;
    if (!same) play({ type: "assign", personId, day: wholeWeek ? "week" : day, stationId });
  };

  const onTime = useCallback((t: number, share: number) => {
    now.current = t;
    if (clock.current) {
      // To the quarter hour, the same as the panel beside it.
      const text = `${dayLabel(msToDay(t))} · ${clockOf(Math.floor(t / 900_000) * 900_000)}`;
      if (clock.current.textContent !== text) clock.current.textContent = text;
    }
    const week = live.current.report;
    // The timeline is wider where the shop is open, so the playhead follows that axis, not the clock.
    const along = live.current.axis ? live.current.axis.toShare(t) : share;
    if (progress.current) progress.current.style.transform = `scaleX(${along.toFixed(4)})`;
    if (thumb.current) thumb.current.style.left = `${(along * 100).toFixed(2)}%`;
    if (week) {
      const stations = stationsAt(week, t);
      // The panel is drawn again only when what it says has changed.
      const key = `${Math.floor(t / 900_000)}|${Object.values(stations)
        .map((s) => `${s.state}${s.jobId}${Math.floor(s.share * 40)}${s.waiting.join()}`)
        .join("|")}`;
      if (key !== live.current.key) {
        live.current.key = key;
        setStatus({ t, stations });
      }
    }
    // The story follows the clock both ways: dragged back, its later lines are still to come.
    const all = live.current.beats;
    let count = 0;
    while (count < all.length && all[count]!.at <= t) count++;
    if (count !== live.current.seen) {
      const newest = all[count - 1];
      if (count > live.current.seen && newest?.where) floor.current?.ping(newest.where, newest.tone);
      // One step forward is heard; a jump along the timeline is not.
      const sent =
        count === live.current.seen + 1 && newest
          ? live.current.report?.shipped.find(
              (order) =>
                newest.title === `Shipped to ${order.customer}` ||
                newest.title.startsWith(`Shipped to ${order.customer}`)
            )
          : undefined;
      if (sent) {
        ring(
          sent.customer,
          sent.lateDays > 0 ? "late" : "shipped",
          { quantity: sent.quantity, item: sent.itemId.replace(/-/g, " "), lateDays: sent.lateDays },
          `${sent.orderId}:sent`
        );
      }
      if (count === live.current.seen + 1 && newest && newest.amount !== 0 && newest.where)
        flyCoins(floor.current?.screenOf(newest.where) ?? null, newest.amount);
      if (count === live.current.seen + 1 && newest && !newest.minor) {
        sound.play(
          newest.amount > 0
            ? "ship"
            : newest.amount < 0
              ? "fee"
              : newest.where === "dock"
                ? "truck"
                : newest.tone === "bad"
                  ? "refuse"
                  : "page"
        );
      }
      live.current.seen = count;
      setSeen(count);
    }
  }, []);
  const onDone = useCallback(() => setPlaying(null), []);

  const scrub = (event: React.PointerEvent<HTMLElement>) => {
    if (!range) return;
    const box = event.currentTarget.getBoundingClientRect();
    const share = Math.min(1, Math.max(0, (event.clientX - box.left) / box.width));
    floor.current?.seek(axis ? axis.toTime(share) : range.start + share * (range.end - range.start));
  };
  /** Jumps to the beat before or after the instant on screen. */
  const hop = useCallback(
    (direction: 1 | -1) => {
      const t = now.current;
      const target =
        direction > 0
          ? beats.find((beat) => beat.at > t + 1)
          : [...beats].reverse().find((beat) => beat.at < t - 60_000);
      if (target) floor.current?.seek(target.at);
    },
    [beats]
  );

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.target instanceof HTMLElement && event.target.closest("input, textarea")) return;
      if (event.key === "h" || event.key === "H") setPanels((on) => !on);
      // Escape closes whatever is open on top: a station's menu, the Words and Products pages, the New run question.
      if (event.key === "Escape") {
        setMenu(null);
        setWords(false);
        setProductOpen(false);
        setAsking(false);
      }
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "z") {
        event.preventDefault();
        goTo(trail.at + (event.shiftKey ? 1 : -1));
      }
      if (playing) {
        if (event.key === " ") {
          event.preventDefault();
          setPaused((on) => !on);
        }
        if (event.key === "ArrowRight") hop(1);
        if (event.key === "ArrowLeft") hop(-1);
      } else if (planning) {
        if (event.key === "ArrowRight") goTo(trail.at + 1);
        if (event.key === "ArrowLeft") goTo(trail.at - 1);
      }
    };
    // A click anywhere else closes the station's menu.
    const onDown = (event: PointerEvent) => {
      if (!(event.target instanceof Element && event.target.closest(".pin"))) setMenu(null);
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("pointerdown", onDown);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("pointerdown", onDown);
    };
  }, [playing, planning, goTo, hop, trail.at]);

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

  // The list keeps the line for this instant in view, so dragging the timeline is easy to follow.
  useEffect(() => {
    if (!playing) return;
    const line = document.querySelector<HTMLElement>(".now-line");
    const list = line?.closest<HTMLElement>(".rail-body");
    if (line && list) {
      list.scrollTo({ top: line.offsetTop - list.clientHeight * 0.4, behavior: scrubbing ? "auto" : "smooth" });
    }
  }, [reached, playing, scrubbing]);

  const upcoming = playing ? (beats[reached] ?? null) : null;
  /** Where an instant sits along the timeline, in percent. */
  const at = (t: number) => (axis ? axis.toShare(t) * 100 : 0);
  const slowAt = useMemo(() => [...new Set(beats.map((beat) => beat.at))], [beats]);
  const jobColor = useMemo(() => {
    const ids = [...new Set((told?.slots ?? []).map((slot) => slot.jobId))].sort(
      (a, b) => Number(a.replace(/\D/g, "")) - Number(b.replace(/\D/g, ""))
    );
    return (jobId: string) => JOB_COLORS[Math.max(0, ids.indexOf(jobId)) % JOB_COLORS.length]!;
  }, [told]);
  const loads = useMemo(() => (report ? stationLoads(report) : []), [report]);
  const busiest = loads.reduce((top, row) => (row.share > top.share ? row : top), {
    stationId: "",
    open: 0,
    busy: 0,
    share: 0
  });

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
  const firstMake = dueNow.find((order) => order.type === "Make")?.id ?? null;
  const firstBuy = dueNow.find((order) => order.type === "Buy")?.id ?? null;
  const coach = guide !== null ? (COACH[guide] ?? null) : null;
  const coachShown = coach !== null && coach.when === mode;
  const coachDone =
    coachShown &&
    ((
      {
        "start-job": applied.some((entry) => entry.said.verb === "Started") || firstMake === null,
        jobs: planTab === "jobs",
        people: planTab === "people"
      } as Record<string, boolean>
    )[coach.id] ??
      false);
  const coachId = coach?.id ?? null;
  useEffect(() => {
    if (!coachDone) return;
    // A beat to see "Done" before the next step slides in.
    const timer = window.setTimeout(
      () => setGuide((index) => (index !== null && COACH[index]?.id === coachId ? index + 1 : index)),
      1100
    );
    return () => window.clearTimeout(timer);
  }, [coachDone, coachId]);
  useEffect(() => {
    // The tickets are on the Tickets page, so the steps about them open it.
    if (coachId === "start-job" || coachId === "order-parts") setPlanTab("materials");
    // The step about stock opens its page, so the player reads it instead of hunting for it.
    if (coachId === "stock") setPlanTab("stock");
  }, [coachId]);
  useEffect(() => {
    // The tour follows the screen: a week that is running or over has its own step.
    setGuide((index) => {
      const current = index === null ? null : COACH[index];
      if (index === null || !current || current.when === mode) return index;
      // Only ever forward: a step the player has passed does not come back.
      if (mode === "play") return Math.max(index, COACH_AT("watch"));
      if (mode === "debrief") return Math.max(index, COACH_AT("verdict"));
      // Back at planning with the tour's last steps unread: it is over.
      return null;
    });
  }, [mode, guide]);
  useEffect(() => {
    if (guide === null) {
      try {
        localStorage.setItem(GUIDED_KEY, "1");
      } catch {
        // Without a store the tour only shows again next time.
      }
    }
  }, [guide]);
  const verdict = useMemo(
    () => (report ? weekVerdict(report, saved.left ?? 0, state.phase === "over", lateOrders, itemName) : []),
    [report, saved.left, state.phase, lateOrders, state.scenario.items]
  );
  const total = score(state.cash, state.goodwill);
  const won = stars(state.cash, state.goodwill);
  const weekNumber = Math.min(state.week + 1, RUN_WEEKS);

  return {
    allEffects,
    asking,
    assign,
    at,
    banner,
    bayOver,
    beats,
    before,
    brokenOn,
    busiest,
    callCard,
    canStop,
    capacity,
    cash,
    chaosText,
    clock,
    closeGuide,
    coach,
    coachDone,
    coachId,
    coachShown,
    dayHot,
    debrief,
    drag,
    dragOver,
    dragging,
    dropJob,
    dueNow,
    fees,
    firstBuy,
    firstMake,
    floor,
    floorCrew,
    glow,
    goTo,
    guide,
    hands,
    inWarehouse,
    itemName,
    jobColor,
    jobDrag,
    jobOpen,
    jobOver,
    lanes,
    lastDay,
    lateOrders,
    latest,
    linked,
    linkedJobs,
    loads,
    menu,
    mode,
    muted,
    newRun,
    onBay,
    onBayClick,
    onDone,
    onDrop,
    onTime,
    openHours,
    openProduct,
    over,
    page,
    panels,
    paperFacts,
    paperQuotes,
    paused,
    pegs,
    picked,
    placeBefore,
    plan,
    planTab,
    planning,
    play,
    playAll,
    playing,
    pointItem,
    productOpen,
    progress,
    queue,
    queued,
    range,
    reached,
    refused,
    report,
    rowOver,
    run,
    schedule,
    scrub,
    scrubbing,
    setAllEffects,
    setAsking,
    setBefore,
    setDayHot,
    setDragOver,
    setGuide,
    setJobDrag,
    setJobOpen,
    setJobOver,
    setLinked,
    setMenu,
    setMonday,
    setMuted,
    setPanels,
    setPaused,
    setPicked,
    setPlanTab,
    setPlaying,
    setPointItem,
    setProductOpen,
    setRowOver,
    setSaved,
    setScrubbing,
    setShift,
    setShownProduct,
    setSpeed,
    setStopped,
    setTrail,
    setWholeWeek,
    setWords,
    shelf,
    shiftOver,
    shortOfCrew,
    shown,
    shownProduct,
    shownSecond,
    slowAt,
    spareAsk,
    speed,
    state,
    stationsOf,
    status,
    step,
    stepTab,
    stepsRef,
    stock,
    stopSaid,
    stopped,
    stops,
    suggestions,
    thumb,
    ticketsOf,
    today,
    told,
    total,
    trail,
    upcoming,
    useStop,
    verdict,
    versus,
    watch,
    weekNumber,
    wholeWeek,
    won,
    words
  };
}

export type Screen = ReturnType<typeof useScreenState>;
export const ScreenContext = createContext<Screen | null>(null);

/** The screen's state, for any part drawn inside App. */
export function useScreen(): Screen {
  const screen = useContext(ScreenContext);
  if (!screen) throw new Error("useScreen is read outside App");
  return screen;
}
