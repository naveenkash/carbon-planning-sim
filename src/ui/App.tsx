// SPDX-License-Identifier: AGPL-3.0-only
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Floor, type FloorHandle, type Queued } from "../floor/Floor.tsx";
import type { BayStock } from "../floor/bays.ts";
import { playRange } from "../floor/playback.ts";
import { type Beat, type StationNow, stationLoads, stationsAt, timeAxis, weekStory } from "../floor/story.ts";
import { weekVerdict } from "../floor/verdict.ts";
import { addDays, DAY_MS, dayLabel, daysBetween, dayToMs, msToDay } from "../game/dates.ts";
import { EXPEDITE_FEE, OVERTIME_FEE, RUSH_FEE, STAR_SCORES, score, stars } from "../game/economy.ts";
import type { DeadlineType } from "../../engine/simulator.js";
import { ReorderRule } from "./ReorderRule.tsx";
import { SecondMachine } from "./SecondMachine.tsx";
import { DEADLINE_MEANS, DEADLINE_NAME, type Explanation, explainMove, type StationCapacity, stationCapacity, whyOrdered } from "../game/explain.ts";
import { advanceWeek, applyMove, currentPlan, DEADLINE_TYPES, isAway, MAX_PRIORITY, newGame, plannedCharges, weekSchedule } from "../game/game.ts";
import { jobIdsForItem, orderIdsOf, ticketsFor } from "../game/pegging.ts";
import { count, daysAway, duration, plural } from "../game/words.ts";
import { Days, Hours, Qty } from "./Value.tsx";
import { product, type ProductNode, type StockGroup, stockLines, ticketParts, SHIPPING_DAYS } from "../game/stock.ts";
import type { GameState, Move, Overtime, WeekReport } from "../game/types.ts";
import { baseOf, CREW, isSecond, PERSON_NAME, type PersonId, type Place, placeName, RUN_WEEKS, secondOf, SELLABLE, type SellableId, STATION_NAME, STATIONS, type StationId } from "../game/world.ts";
import { BikeDrawing } from "./BikeDrawing.tsx";
import { Count } from "./Count.tsx";
import { COACH, Coach, WORDS } from "./Coach.tsx";
import { Tips } from "./Tips.tsx";
import { IconAlert, IconBack, IconCheck, IconDot, IconForward, IconGrip, IconHome, IconPanels, IconPause, IconPlay, IconPlus } from "./icons.tsx";

const SAVE_KEY = "due-date:run";
const GUIDED_KEY = "due-date:guided";
const SPEEDS = [0.5, 1, 2, 4];
/** Why a job runs behind the one before it, by the column Carbon's job order decided on. */
const QUEUE_RULE: Record<string, string> = {
  deadlineType: "its deadline type comes later",
  dueDate: "it is due later",
  priority: "its priority number is higher",
  createdAt: "it was released later",
  id: "it was released later"
};
const DEADLINE_SHORT: Record<DeadlineType, string> = { ASAP: "ASAP", "Hard Deadline": "Hard", "Soft Deadline": "Soft", "No Deadline": "None" };
const DAY_LETTER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
/** A station's week of load, read out day by day. */
const loadLabel = (row: StationCapacity) =>
  row.days
    .map((day, index) => (day.hours === 0 ? `${DAY_LETTER[index]}: nobody there` : `${DAY_LETTER[index]}: ${Math.round(day.booked)} of ${Math.round(day.hours)} hours`))
    .slice(0, row.days[5]!.hours > 0 ? 6 : 5)
    .join(", ");
const STATION_SHORT: Record<StationId, string> = { saw: "Saw", welder: "Weld", paint: "Paint", bench: "Bench" };
const STATION_COLOR: Record<StationId, string> = { saw: "#2f6fde", welder: "#e2530a", paint: "#0d8ea0", bench: "#8b4fd6" };
/** A second machine wears its station's colour and its short name with a 2. */
const colorOf = (place: string) => STATION_COLOR[baseOf(place)];
/** One colour for each job, so a job reads the same in every lane of the schedule. */
const JOB_COLORS = ["#2f6fde", "#e2530a", "#17734a", "#8b4fd6", "#b98300", "#0d8ea0", "#c2337a", "#5b6470"];
const money = (value: number) =>
  `${value < 0 ? "−" : ""}$${Math.abs(Math.round(value)).toLocaleString("en-US")}`;
const signed = (value: number) => (value > 0 ? `+${money(value)}` : money(value));
const whole = (value: number) => String(Math.round(value));
const thousands = (value: number) => Math.round(value).toLocaleString("en-US");
const clockOf = (t: number) => {
  const minutes = Math.floor((((t % DAY_MS) + DAY_MS) % DAY_MS) / 60_000);
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
};
/** Takes a part of the screen that has slid away out of reach of the mouse and keyboard. */
/** A rule in at most two sentences. The rest waits behind "More", so the panel stays short. */
function Lesson({ text }: { text: string }) {
  const [all, setAll] = useState(false);
  const sentences = text.match(/[^.!?]+[.!?]+(\s|$)/g) ?? [text];
  const short = sentences.slice(0, 2).join("").trim();
  const more = sentences.length > 2;
  return (
    <p>
      {all || !more ? text : short}
      {more && (
        <>
          {" "}
          <button className="act" aria-expanded={all} onClick={() => setAll(!all)}>
            {all ? "Less" : "More"}
          </button>
        </>
      )}
    </p>
  );
}
const away = (gone: boolean): Record<string, string> => (gone ? { inert: "" } : {});

/** `left` is how many suggestions were due and unreleased when the last week ran: the result names them. */
type Saved = { state: GameState; view: "plan" | "debrief"; left?: number };
type Dragging = "release" | "shift" | null;
/** One move of this week's planning, what it changed, and the state it left. */
type Step = { move: Move; said: Explanation; state: GameState };
/** The week's moves in order. `at` moves are applied; the rest can be played forward again. */
type Trail = { base: GameState; steps: Step[]; at: number };

function seedFromUrl(): number | null {
  const raw = new URLSearchParams(window.location.search).get("seed");
  const seed = raw === null ? Number.NaN : Number(raw);
  return Number.isInteger(seed) && seed >= 0 && seed < 2 ** 31 ? seed : null;
}

function load(): Saved | null {
  try {
    const saved = JSON.parse(localStorage.getItem(SAVE_KEY) ?? "null") as Saved | null;
    if (!saved?.state?.scenario?.today || !Array.isArray(saved.state.history)) return null;
    // A run saved by an older version of the rules cannot be carried on.
    if (typeof saved.state.nextJobNumber !== "number" || !saved.state.roster) return null;
    const wanted = seedFromUrl();
    return wanted !== null && wanted !== saved.state.seed ? null : saved;
  } catch {
    return null;
  }
}

function start(seed: number): Saved {
  const url = new URL(window.location.href);
  url.searchParams.set("seed", String(seed));
  window.history.replaceState(null, "", url);
  return { state: newGame(seed), view: "plan" };
}

const randomSeed = () => Math.floor(Math.random() * 1_000_000);

const TIPS = [
  "Carbon’s planner read your orders and your stock, and wrote a ticket for each thing to make or buy. Press Start job or Order parts on the ones marked “Do it now”. Nothing happens until you do.",
  "Each station works on the job that is due first. Rushing a job puts it at the front, and every job behind it finishes later.",
  "New this week: a sales forecast. The planner now also plans for bikes it expects customers to order, so there are more tickets. Making ahead is how you ship orders that leave too little time.",
  "Too much work for one station? Drag Saturday or Evenings onto it to open it longer."
];
const DEFAULT_TIP =
  "Do the tickets marked “Do it now”, add hours where a station has too much work, then run the week. Every change you make is explained here.";

const hours = duration;
const STOCK_GROUPS: [StockGroup, string][] = [
  ["sell", "You sell"],
  ["make", "You make"],
  ["buy", "You buy"]
];

/** One item of a product's tree, with its stations when the shop makes it, then its own parts. */
function ProductRow({ node, depth }: { node: ProductNode; depth: number }) {
  return (
    <>
      <li className={`node ${node.source === "Make" ? "made" : "bought"}`} style={{ paddingLeft: 10 + depth * 18 }}>
        <div className="node-line">
          <b>
            {depth > 0 ? <Qty n={node.quantity} name={node.name} /> : node.name}
          </b>
          <span className={`kind ${node.source === "Make" ? "make" : ""}`}>{node.source === "Make" ? "MADE HERE" : "BOUGHT"}</span>
          <span className="have num" data-tip="On the shelf now">
            have {node.onHand}
          </span>
        </div>
        {node.source === "Make" ? (
          <ol className="route">
            {node.steps.map((step) => (
              <li key={step.name}>
                <b>{step.name}</b>
                <small>
                  at the <strong>{step.station}</strong>
                </small>
                <span className="num">
                  <Hours value={step.hoursEach} />
                  {step.setupHours > 0 && (
                    <>
                      {" + "}
                      <Hours value={step.setupHours} /> setup
                    </>
                  )}
                </span>
              </li>
            ))}
          </ol>
        ) : null}
        {node.source === "Buy" && (
          <p className="lead">
            Arrives <Days value={node.leadTimeDays} /> after you order it
          </p>
        )}
      </li>
      {node.children.map((child) => (
        <ProductRow key={child.itemId} node={child} depth={depth + 1} />
      ))}
    </>
  );
}

const nth = (n: number) => `${n}${n % 100 >= 11 && n % 100 <= 13 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th")}`;
const COACH_AT = (id: string) => COACH.findIndex((step) => step.id === id);
/** The Plan page a move shows up on, so the game can point there. */
const TAB_OF: Partial<Record<Move["type"], "materials" | "jobs" | "people">> = {
  rush: "jobs",
  policy: "materials",
  deadline: "jobs",
  priority: "jobs",
  call: "jobs",
  assign: "people",
  machine: "people",
  overtime: "people"
};

/** How a move reads at a glance: bad if it hurt something, good if it only helped. */
const toneOf = (said: Explanation) =>
  said.effects.some((effect) => effect.tone === "bad")
    ? "bad"
    : said.effects.some((effect) => effect.tone === "good")
      ? "good"
      : "plain";

/** The whole game: the floor, the week's paperwork, the week as it plays, and its result. */
export function App() {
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
      localStorage.setItem(SAVE_KEY, JSON.stringify(saved));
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
        return;
      }
      const said = explainMove(state, result.state, move);
      setRefused(null);
      setTrail((old) => ({
        base: old.base,
        steps: [...old.steps.slice(0, old.at), { move, said, state: result.state }],
        at: old.at + 1
      }));
      setSaved({ state: result.state, view: "plan" });
      if (said.where) floor.current?.ping(said.where, toneOf(said));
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
        ? stock.map((line): BayStock => ({ itemId: line.itemId, onHand: line.onHand, tone: line.short > 0 ? "short" : line.suggested > 0 ? "wanted" : "ok" }))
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
  const ticketsOf = (orderId: string) => suggestions.filter((ticket) => orderIdsOf(pegs.get(ticket.id) ?? []).includes(orderId));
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
    if (bayOver && inWarehouse) document.querySelector(`[data-bay="${bayOver}"]`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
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
    () => (told ? weekStory(told, (id) => names.find((item) => item.id === id)?.name ?? id) : []),
    [told, names]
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
    const together = beats.slice(0, reached).filter((beat) => beat.at === latest.at && beat.where === latest.where && !beat.minor);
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
    setSaved({ state: next, view: "debrief", left: dueNow.length });
    setTrail({ base: next, steps: [], at: 0 });
    floor.current?.home();
    watch(ran);
  };

  const newRun = (seed: number) => {
    const fresh = start(seed);
    setAsking(false);
    setPlaying(null);
    setRefused(null);
    setSaved(fresh);
    setTrail({ base: fresh.state, steps: [], at: 0 });
    floor.current?.home();
  };

  const onDrop = (event: React.DragEvent, target: string) => {
    event.preventDefault();
    setDragOver(null);
    setDragging(null);
    const [type, value] = event.dataTransfer.getData("text/plain").split(":");
    if (type === "release" && value) play({ type: "release", plannedOrderId: value });
    if (type === "shift" && value && (STATIONS as readonly string[]).includes(target)) {
      play({ type: "overtime", stationId: target as StationId, shift: value as Overtime });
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
   * A job dropped on another takes the place before or after it, by priority. Carbon looks at priority
   * only between jobs with the same deadline type and due date, so a drop anywhere else is refused with the reason.
   */
  const dropJob = (movingId: string, targetId: string) => {
    const moving = state.scenario.jobs.find((job) => job.id === movingId);
    const target = state.scenario.jobs.find((job) => job.id === targetId);
    if (!moving || !target || moving.id === target.id) return;
    if (moving.deadlineType !== target.deadlineType) {
      setRefused(`${moving.id} stays where it is: its deadline type is not the same as that of ${target.id}, and the type decides first. Press Change to set it.`);
      return;
    }
    if (moving.dueDate !== target.dueDate) {
      setRefused(`${moving.id} stays where it is: it is not due the same day as ${target.id}, and the due date decides before priority does.`);
      return;
    }
    const up = queue.indexOf(movingId) > queue.indexOf(targetId);
    const priority = up ? target.priority - 1 : target.priority + 1;
    if (priority < 1 || priority > MAX_PRIORITY) {
      setRefused(`${target.id} already has priority ${target.priority}, the ${up ? "first" : "last"} there is. Change its priority, then try again.`);
      return;
    }
    if (priority !== moving.priority) play({ type: "priority", jobId: moving.id, priority });
  };
  const setShift = (stationId: StationId, shift: Overtime | null) => {
    setMenu(null);
    if ((state.overtime[stationId] ?? null) !== shift) play({ type: "overtime", stationId, shift });
  };
  const capacity = useMemo(() => stationCapacity(state), [state]);
  // While a week plays, the floor and the timeline show that week's machines, not next week's.
  const shownSecond = playing
    ? ((Object.keys(playing.crew).find(isSecond) as Place | undefined) ?? null) && baseOf(Object.keys(playing.crew).find(isSecond)!)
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
    () => Object.fromEntries(capacity.map((row) => [row.stationId, row.crew[0]?.length ?? 0])),
    [capacity]
  );
  /** Stations with a weekday nobody is assigned to. */
  const shortOfCrew = capacity.filter((row) => row.crew.slice(0, 5).some((names) => names.length === 0)).map((row) => row.stationId);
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
        direction > 0 ? beats.find((beat) => beat.at > t + 1) : [...beats].reverse().find((beat) => beat.at < t - 60_000);
      if (target) floor.current?.seek(target.at);
    },
    [beats]
  );

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.target instanceof HTMLElement && event.target.closest("input, textarea")) return;
      if (event.key === "h" || event.key === "H") setPanels((on) => !on);
      if (event.key === "Escape") setMenu(null);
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
    if (row && list) list.scrollTo({ top: row.offsetTop - (list.clientHeight - row.offsetHeight) / 2, behavior: "smooth" });
  }, [trail.at]);

  // The history strip keeps the change being read in view when the strip is longer than the panel.
  useEffect(() => {
    const strip = stepsRef.current;
    const at = strip?.querySelector<HTMLElement>(".at");
    if (strip && at) strip.scrollTo({ left: at.offsetLeft - (strip.clientWidth - at.offsetWidth) / 2, behavior: "smooth" });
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

  /** A station's state in a few words, for its label on the floor and the panel. */
  /** A station's state in a few words: a headline, and a line that says why or what comes next. */
  const sayNow = (now: StationNow): { head: string; why: string; short: string } => {
    const until = (at: number | null) => (at === null ? "next week" : `${dayLabel(msToDay(at)).slice(0, 3)} ${clockOf(at)}`);
    const next = now.next
      ? `Next: ${now.next.jobId} at ${until(now.next.at)}${
          now.next.from ? `. It is on the ${placeName(now.next.from)} now` : ""
        }`
      : "Done for the week";
    const hands = now.crew.length === 0 ? "" : now.crew.length === 1 ? `${now.crew[0]} is on it` : `${now.crew.join(" and ")} share it`;
    if (now.state === "running") {
      return { head: `${now.jobId} · ${now.step}`, why: hands, short: `${now.jobId} ${Math.round(now.share * 100)}%` };
    }
    if (now.state === "unstaffed") {
      return { head: "Nobody here", why: "No one is assigned today, so it makes nothing", short: "no crew" };
    }
    if (now.state === "paused") {
      return { head: `${now.jobId} · ${now.step}`, why: `Shift over. Goes on ${until(now.opensAt)}`, short: `${now.jobId} stopped` };
    }
    if (now.state === "down") return { head: "Broken", why: `Repaired ${until(now.opensAt)}`, short: "broken" };
    if (now.state === "closed") {
      return { head: "Closed", why: now.opensAt === null ? "Does not open again this week" : `Opens ${until(now.opensAt)}`, short: "closed" };
    }
    return { head: now.crew.length > 0 ? `Free · ${now.crew.join(", ")}` : "Free", why: next, short: "free" };
  };
  const upcoming = playing ? beats[reached] ?? null : null;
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
  const busiest = loads.reduce((top, load) => (load.share > top.share ? load : top), { stationId: "", open: 0, busy: 0, share: 0 });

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
    const timer = window.setTimeout(() => setGuide((at) => (at !== null && COACH[at]?.id === coachId ? at + 1 : at)), 1100);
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
    setGuide((at) => {
      const now = at === null ? null : COACH[at];
      if (at === null || !now || now.when === mode) return at;
      // Only ever forward: a step the player has passed does not come back.
      if (mode === "play") return Math.max(at, COACH_AT("watch"));
      if (mode === "debrief") return Math.max(at, COACH_AT("verdict"));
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
  const verdict = useMemo(() => (report ? weekVerdict(report, saved.left ?? 0, state.phase === "over", lateOrders) : []), [report, saved.left, state.phase, lateOrders]);
  const total = score(state.cash, state.goodwill);
  const won = stars(state.cash, state.goodwill);
  const weekNumber = Math.min(state.week + 1, RUN_WEEKS);

  return (
    <div
      className={`app is-${mode} ${panels ? "" : "bare"} ${dragging ? `dragging-${dragging}` : ""} ${coachShown ? `coach-${coach.id}` : ""}`}
    >
      <Floor
        ref={floor}
        report={playing}
        still={report}
        queued={queued}
        stock={shelf}
        hotBay={inWarehouse ? rowOver : null}
        onBay={onBay}
        onBayClick={onBayClick}
        nameOf={itemName}
        restDown={state.chaos?.type === "machine-down" && !playing ? state.chaos.stationId : null}
        speed={speed}
        paused={paused || scrubbing}
        slowAt={slowAt}
        crew={floorCrew}
        second={shownSecond}
        onTime={onTime}
        onDone={onDone}
      >
        {latest?.where && !(STATIONS as readonly string[]).includes(latest.where) && (
          <div key={latest.key} data-anchor={latest.where} className="pin">
            <div className={`callout ${banner?.tone ?? latest.tone}`}>
              <i />
              <span>{banner?.title ?? latest.title}</span>
              {(banner?.amount ?? 0) !== 0 && <b>{signed(banner!.amount)}</b>}
            </div>
          </div>
        )}
      </Floor>

      <nav className="stations" aria-label="Stations">
        {STATIONS.map((id) => {
          const shift = state.overtime[id];
          const hours = openHours(id);
          const choices: { shift: Overtime | null; name: string; note: string; price: string }[] = [
            { shift: null, name: "Normal hours", note: "Monday to Friday, 08:00 to 16:00", price: "Free" },
            { shift: "saturday", name: "Add a Saturday", note: "8 more hours this week", price: money(OVERTIME_FEE.saturday) },
            { shift: "evening", name: "Add evenings", note: "Open until 22:00 every weekday", price: money(OVERTIME_FEE.evening) }
          ];
          return (
            <div key={id} className={`slot ${menu === id ? "open" : ""}`}>
              <button
                className={`station ${dragOver === id ? "over" : ""} ${shift ? "boosted" : ""}`}
                data-state={playing ? status?.stations[id]?.state : undefined}
                data-tip={
                  playing
                    ? `${status?.stations[id] ? Object.values(sayNow(status.stations[id]!)).slice(0, 2).filter(Boolean).join(". ") : ""}. Click to look closer.`
                    : `Open ${hours} hours this week. Click to add or take away hours.`
                }
                aria-expanded={menu === id}
                onPointerEnter={() => floor.current?.ping(id)}
                onClick={() => (planning ? setMenu(menu === id ? null : id) : floor.current?.focus(id))}
                onDragOver={(event) => {
                  event.preventDefault();
                  event.stopPropagation();
                  setDragOver(id);
                }}
                onDragLeave={() => setDragOver(null)}
                onDrop={(event) => {
                  event.stopPropagation();
                  onDrop(event, id);
                }}
              >
                <b>{STATION_NAME[id]}</b>
                {playing ? (
                  <>
                    <em>{status?.stations[id] ? sayNow(status.stations[id]!).short : ""}</em>
                    <u style={{ scale: `${status?.stations[id]?.state === "running" ? status.stations[id]!.share.toFixed(3) : 0} 1` }} />
                  </>
                ) : (
                  <>
                    <em>
                      <Hours value={hours} whole />
                    </em>
                    <IconPlus />
                  </>
                )}
              </button>
              {menu === id && (
                <div className="menu paper" role="menu" aria-label={`Hours at the ${STATION_NAME[id]}`}>
                  <h3>Hours at the {STATION_NAME[id]} this week</h3>
                  {choices.map((choice) => (
                    <button
                      key={choice.name}
                      role="menuitemradio"
                      aria-checked={(shift ?? null) === choice.shift}
                      className={(shift ?? null) === choice.shift ? "on" : ""}
                      onClick={() => setShift(id, choice.shift)}
                    >
                      <i />
                      <span>
                        <b>{choice.name}</b>
                        <small>{choice.note}</small>
                      </span>
                      <span className="num">{choice.price}</span>
                    </button>
                  ))}
                  <p>More hours help only at the station where jobs are waiting.</p>
                </div>
              )}
            </div>
          );
        })}
      </nav>

      <div
        className={`dropzone ${dragOver === "floor" ? "over" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setDragOver("floor");
        }}
        onDragLeave={() => setDragOver(null)}
        onDrop={(event) => onDrop(event, "floor")}
      >
        <span>Drop here to start it</span>
      </div>

      <header className="bar">
        <div className="mark paper">
          <strong>Due Date</strong>
          <i className="sep" />
          <div className="when">
            <span ref={clock} key={playing ? "live" : today} className={playing ? "" : "is-today"}>
              {dayLabel(playing ? playing.startDay : today)}
              {!playing && (
                <small>
                  Week {weekNumber} of {RUN_WEEKS}
                </small>
              )}
            </span>
            <div className="weeks" aria-label={`Week ${weekNumber} of ${RUN_WEEKS}`}>
              {Array.from({ length: RUN_WEEKS }, (_, i) => (
                <i key={i} className={i < state.week ? "done" : i === state.week ? "now" : ""} />
              ))}
            </div>
          </div>
        </div>
        <div className="score paper">
          {lateOrders > 0 && (
            <span className="late" data-tip="Orders past their due day. Each loses 10% of its price a day and is lost after 14 days.">
              {lateOrders} late
            </span>
          )}
          <div className="stat" data-tip="Money in the bank. Sales add to it; parts, overtime, fees and stock on the shelf take from it.">
            <small>Cash <i className="info" aria-hidden="true">i</i></small>
            <Count value={cash} format={money} className={cash < 0 ? "bad" : ""} />
          </div>
          <div className="stat" data-tip="How much customers trust you, 0 to 100. On-time orders raise it; late, declined and lost orders lower it. It counts toward your score.">
            <small>Goodwill <i className="info" aria-hidden="true">i</i></small>
            <Count value={state.goodwill} format={whole} />
          </div>
          <i className="sep" />
          <div className="tools">
            <button className="ib" aria-label="Reset the view" data-tip="Move the camera back to the whole floor" onClick={() => floor.current?.home()}>
              <IconHome />
            </button>
            <button className="ib" aria-label="Show or hide the panels" data-tip="Show or hide the panels (H)" onClick={() => setPanels((on) => !on)}>
              <IconPanels />
            </button>
            <button className="ib text" data-tip="What you build: each bike's parts, stations and hours" onClick={() => setProductOpen(true)}>
              Products
            </button>
            <button className="ib text" data-tip="What the words in the game mean" onClick={() => setWords(true)}>
              Words
            </button>
            <button className="ib text" data-tip="Take the first-week tour again, one task at a time" onClick={() => setGuide(0)}>
              How to play
            </button>
            <button className="ib text" data-tip="Give up this run and open a new shop" onClick={() => setAsking(true)}>
              New run
            </button>
          </div>
        </div>
      </header>

      <aside className="rail left paper" {...away(mode !== "plan" || !panels)}>
        <div className="rail-head">
          <h1>Orders</h1>
        </div>
        <div className="rail-body">
          <h2 className="sec" data-tip="Ship by the due day for the full price. Each late day costs 10%.">
            <span>Customer orders <i className="info" aria-hidden="true">i</i></span> <b>{state.orders.length}</b>
          </h2>
          {state.orders.length === 0 && <p className="empty">No open orders.</p>}
          {[...state.orders]
            .sort((a, b) => a.promisedDate.localeCompare(b.promisedDate))
            .map((order) => {
              const late = daysBetween(order.promisedDate, today);
              const left = daysBetween(today, order.promisedDate);
              const isNew = state.newOrderIds.includes(order.id);
              const soon = order.promisedDate <= lastDay;
              return (
                <article
                  key={order.id}
                  className={`row ${late > 0 ? "overdue" : soon ? "soon" : ""} ${glow(order.id)} ${linked?.orders.includes(order.id) ? "linked" : ""}`}
                  onPointerEnter={() => setLinked({ orders: [order.id], ticket: null, itemId: order.itemId })}
                  onPointerLeave={() => setLinked(null)}
                >
                  <div className="line">
                    <b>
                      {order.customer}
                      {isNew && <span className="tag">NEW</span>}
                    </b>
                    <span className="num">{money(order.payout)}</span>
                  </div>
                  <div className="line">
                    <span className="sub">
                      <Qty n={order.quantity} name={itemName(order.itemId)} />
                    </span>
                    <span className="meta">
                      {late > 0
                        ? `${late} ${late === 1 ? "day" : "days"} late`
                        : (
                          <>
                            Due {dayLabel(order.promisedDate)} <i className="away">{daysAway(left)}</i>
                          </>
                        )}
                    </span>
                  </div>
                  {planning &&
                    (() => {
                      const count = ticketsOf(order.id).length;
                      return (
                        <span className="needs">
                          {count === 0 ? "Nothing more to start for this order" : `${count} ${count === 1 ? "ticket is" : "tickets are"} for this order`}
                        </span>
                      );
                    })()}
                  {isNew && planning && (
                    <div className="line">
                      <span />
                      <button
                        className="act"
                        data-tip="Turn this order down. You lose a little goodwill, but an order you cannot ship on time costs more."
                        onClick={() => play({ type: "decline", orderId: order.id })}
                      >
                        Decline
                      </button>
                    </div>
                  )}
                </article>
              );
            })}

          <h2 className="sec">
            Trucks on the way <b>{state.scenario.purchaseOrders.length}</b>
          </h2>
          {state.scenario.purchaseOrders.length === 0 && <p className="empty">Nothing on order.</p>}
          {state.scenario.purchaseOrders.map((po) => {
            const pulled = state.expeditedThisWeek[po.id] !== undefined;
            // Where the supplier can bring the truck in to: a week sooner, but not before tomorrow.
            const tomorrow = addDays(today, 1);
            const weekSooner = addDays(po.dueDate, -7);
            const sooner = weekSooner < tomorrow ? tomorrow : weekSooner;
            const canPull = sooner < po.dueDate && !state.expeditedEver.includes(po.id);
            return (
              <article key={po.id} className={`row ${po.dueDate <= lastDay ? "soon" : ""} ${glow(po.id)}`}>
                <div className="line">
                  <b>
                    <Qty n={po.quantity} name={itemName(po.itemId)} />
                  </b>
                  <span className="id">{po.id}</span>
                </div>
                <div className="line">
                  <span className="meta">Arrives {dayLabel(po.dueDate)}</span>
                  {planning && pulled && (
                    <button
                      className="act"
                      data-tip={`Put this truck back to ${dayLabel(state.expeditedThisWeek[po.id]!)} and get the ${money(EXPEDITE_FEE)} back`}
                      onClick={() => play({ type: "expedite", poId: po.id })}
                    >
                      Undo: back to {dayLabel(state.expeditedThisWeek[po.id]!).slice(4)}
                    </button>
                  )}
                  {planning && !pulled && canPull && (
                    <button
                      className="act"
                      data-tip={`Pay the supplier ${money(EXPEDITE_FEE)} to deliver on ${dayLabel(sooner)} instead of ${dayLabel(po.dueDate)}. Do it when a job needs these parts sooner. Works once for each order.`}
                      onClick={() => play({ type: "expedite", poId: po.id })}
                    >
                      Deliver sooner · {money(EXPEDITE_FEE)}
                    </button>
                  )}
                  {planning && !pulled && !canPull && (
                    <span className="meta" data-tip="The supplier cannot deliver this order any sooner.">
                      Cannot come sooner <i className="info" aria-hidden="true">i</i>
                    </span>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      </aside>

      <aside className="rail right paper" {...away(mode !== "plan" || !panels)}>
        <div className="rail-head">
          <h1>Plan</h1>
          <div className="tabs" role="tablist" aria-label="Planning screens">
            {(
              [
                ["materials", "Tickets", dueNow.length, "What to make and buy this week. In Carbon: Planning, Material Planning."],
                ["stock", "Stock", null, "What is on the shelf, what is on the way, and what is already promised. In Carbon: Inventory, and an item's bill of material and bill of process."],
                ["jobs", "Jobs", state.scenario.jobs.length, "The jobs you started, and which one goes first. In Carbon: Scheduling, Priorities."],
                ["people", "People", shortOfCrew.length > 0 ? String(shortOfCrew.length) : null, "Who works at which station each day. In Carbon: Planning, Resource Planning."]
              ] as const
            ).map(([id, label, count, tip]) => (
              <button
                key={id}
                role="tab"
                aria-selected={planTab === id}
                className={planTab === id ? "on" : ""}
                data-tip={tip}
                onClick={() => setPlanTab(id)}
              >
                {label}
                {count !== null && <b className={typeof count === "string" ? "alert" : ""}>{count}</b>}
                {stepTab === id && planTab !== id && <i className="changed" aria-label="Your last change shows here" />}
              </button>
            ))}
          </div>
        </div>
        <div className="rail-body" key={planTab}>
          {planTab === "materials" && (<>
          <h2 className="sec">
            To make and buy <b>{dueNow.length} this week</b>
          </h2>
          {state.week === 0 && (
            <p className="sec-note">
              Carbon’s planner suggests these. Nothing is made or bought until you press the button.
            </p>
          )}
          {suggestions.length === 0 && <p className="empty">Nothing to make or buy right now.</p>}
          {shown.map((order) => {
            const overdue = order.releaseDate < today;
            const due = order.releaseDate <= lastDay;
            return (
              <article
                key={order.id}
                onPointerEnter={() => setLinked({ orders: orderIdsOf(pegs.get(order.id) ?? []), ticket: order.id })}
                onPointerLeave={() => setLinked(null)}
                className={`ticket ${due ? "due" : "later"} ${due && pointItem === order.itemId ? "point" : ""} ${
                  linked && linked.ticket === null && orderIdsOf(pegs.get(order.id) ?? []).includes(linked.orders[0]!) ? "linked" : ""
                } ${
                  (coachId === "start-job" && order.id === firstMake) || (coachId === "order-parts" && order.id === firstBuy) ? "coach-target" : ""
                }`}
                data-tip={(() => {
                  const item = plan.items.find((entry) => entry.itemId === order.itemId);
                  return `Why: ${item ? whyOrdered(item, order).replace("By then", `by ${dayLabel(order.dueDate)}`) : "it keeps enough on the shelf."}`;
                })()}
                {...(planning ? drag("release", order.id) : {})}
              >
                <span className="grip">
                  <IconGrip />
                </span>
                <div className="line">
                  <b>
                    <span className={`kind ${order.type === "Make" ? "make" : ""}`}>{order.type === "Make" ? "MAKE" : "BUY"}</span>
                    <Qty n={order.quantity} name={itemName(order.itemId)} />
                  </b>
                  {planning && (
                    <button
                      className="btn"
                      data-tip={order.type === "Make" ? "Start this job on the floor" : "Order these parts from the supplier"}
                      onClick={() => play({ type: "release", plannedOrderId: order.id })}
                    >
                      {order.type === "Make" ? "Start job" : "Order parts"}
                    </button>
                  )}
                </div>
                {/* One date a ticket: the day to act while it waits, the day it is needed once it is time. */}
                <span
                  className="meta"
                  data-tip={due ? undefined : `${order.type === "Make" ? "It must be finished by" : "It must arrive by"} ${dayLabel(order.dueDate)}.`}
                >
                  <strong>{overdue ? "Late: do it now" : due ? "Do it now" : `Not yet: from ${dayLabel(order.releaseDate)}`}</strong>
                  {due && `${order.type === "Make" ? "Finish it by" : "It must arrive by"} ${dayLabel(order.dueDate)}`}
                </span>
                {(() => {
                  const sources = pegs.get(order.id) ?? [];
                  if (sources.length === 0) return null;
                  const customers = (ids: string[]) =>
                    [...new Set(ids.map((id) => state.orders.find((card) => card.id === id)?.customer).filter(Boolean))].join(", ");
                  const said = sources.map((source) =>
                    source.type === "order"
                      ? `${source.customer}’s order`
                      : source.type === "forecast"
                        ? "expected sales"
                        : source.type === "job"
                          ? source.jobId
                          : source.type === "ticket"
                            ? `the ticket for ${count(source.makes, itemName(source.itemId))}${source.orderIds.length > 0 ? ` (${customers(source.orderIds)})` : ""}`
                            : `${Math.round(source.quantity)} spare`
                  );
                  // One line: the first three, then how many more.
                  const spare = sources.some((source) => source.type === "extra") ? said.pop()! : null;
                  const head = said.slice(0, 3);
                  return (
                    <span className="for">
                      For <b>{head.join(", ")}</b>
                      {said.length > head.length && ` and ${said.length - head.length} more`}
                      {spare && (said.length > 0 ? `, plus ${spare}` : spare)}
                    </span>
                  );
                })()}
                {due &&
                  (() => {
                    if (order.type === "Buy") {
                      const line = stock.find((entry) => entry.itemId === order.itemId);
                      return line ? (
                        <span className="uses" data-tip="Open the Stock page to see every item">
                          You have <b className="num">{line.onHand}</b>, with <b className="num">{line.coming}</b> on the way.
                        </span>
                      ) : null;
                    }
                    const parts = ticketParts(state, order);
                    return parts.length > 0 ? (
                      <span
                        className="uses"
                        data-tip="The parts this job uses"
                      >
                        Uses{" "}
                        {parts.map((part, index) => (
                          <span key={part.itemId} className={part.onHand < part.needed ? "lack" : ""}>
                            <b className="num">{part.needed}</b> {plural(part.name, part.needed)} (have {part.onHand}){index < parts.length - 1 && ","}
                          </span>
                        ))}
                      </span>
                    ) : null;
                  })()}
              </article>
            );
          })}
          {suggestions.length > shown.length && (
            <p className="empty">and {suggestions.length - shown.length} more for later weeks</p>
          )}

          </>)}
          {planTab === "stock" && (
            <>
              <h2 className="sec" data-tip="Point at a row to find its bay on the floor.">
                <span>On the shelf <i className="info" aria-hidden="true">i</i></span> <b>{dayLabel(today)}</b>
              </h2>
              <div className="inv-cols" aria-hidden="true">
                <span />
                <span>On shelf</span>
                <span>On the way</span>
                <span>Already promised</span>
              </div>
              {STOCK_GROUPS.map(([group, label]) => (
                <section key={group} className="inv-group">
                  <h3>{label}</h3>
                  {stock
                    .filter((line) => line.group === group)
                    .map((line) => (
                      <article
                        key={line.itemId}
                        className={`inv ${line.short > 0 ? "short" : line.suggested > 0 ? "wanted" : ""} ${bayOver === line.itemId ? "hot" : ""}`}
                        data-bay={line.itemId}
                        onMouseEnter={() => setRowOver(line.itemId)}
                        onMouseLeave={() => setRowOver(null)}
                      >
                        <div className="inv-nums">
                          <b>{line.name}</b>
                          <span className="num" aria-label={`${line.onHand} on the shelf`}>
                            {line.onHand}
                          </span>
                          <span className="num" aria-label={`${line.coming} on the way`}>
                            {line.coming}
                          </span>
                          <span className="num" aria-label={`${line.needed} already promised`}>
                            {line.needed}
                          </span>
                        </div>
                        {(line.short > 0 || line.suggested > 0) && (
                          <div className="inv-do">
                            {line.short > 0 && <span className="pill">{line.short} short</span>}
                            {line.suggested > 0 && (
                              <button
                                className="btn quiet"
                                onClick={() => {
                                  setPlanTab("materials");
                                  setPointItem(line.itemId);
                                }}
                              >
                                {group === "buy" ? "Buy" : "Make"} {line.suggested} · show ticket
                              </button>
                            )}
                          </div>
                        )}
                        {group === "buy" && (
                          <p className="inv-facts" data-tip="What the supplier sets: how long a delivery takes, the pack size and the smallest order.">
                            {[
                              `${line.leadTimeDays} days to arrive`,
                              line.orderMultiple > 1 ? `packs of ${line.orderMultiple}` : null,
                              line.minimumOrder > 1 ? `at least ${line.minimumOrder}` : null
                            ]
                              .filter(Boolean)
                              .join(" · ")}{" "}
                            <i className="info" aria-hidden="true">i</i>
                          </p>
                        )}
                        {group !== "sell" && (
                          <ReorderRule
                            name={line.name}
                            policy={line.policy}
                            step={Math.max(1, line.orderMultiple)}
                            canEdit={planning}
                            onChange={(change) => play({ type: "policy", itemId: line.itemId, change })}
                          />
                        )}
                        {group === "sell" && (
                          <button
                            className="act"
                            data-tip="Its parts, its stations and how long one takes"
                            onClick={() => openProduct(line.itemId as SellableId)}
                          >
                            What it is made of
                          </button>
                        )}
                      </article>
                    ))}
                </section>
              ))}
            </>
          )}
          {planTab === "people" && (
            <>
              <h2 className="sec">Crew plan</h2>
              <p className="sec-note">
                A station makes nothing on a day with nobody at it. Click a day to move someone.
              </p>
              <div className="board" role="grid" aria-label="Crew plan">
                <div className="board-row head" role="row">
                  <span />
                  {[0, 1, 2, 3, 4].map((day) => (
                    <span key={day} role="columnheader">
                      {dayLabel(addDays(today, day)).slice(0, 3)}
                    </span>
                  ))}
                </div>
                {CREW.map((person) => {
                  const open = picked?.personId === person.id ? picked : null;
                  return (
                    <div key={person.id} className={`person ${open ? "open" : ""}`}>
                      <div className="board-row" role="row">
                        <span className="who" data-tip={`${person.name} is trained on the ${person.abilities.map((id) => STATION_NAME[id]).join(" and the ")}.`}>
                          <b>{person.name}</b>
                          <small>{person.abilities.map((id) => STATION_SHORT[id]).join(" · ")}</small>
                        </span>
                        {[0, 1, 2, 3, 4].map((day) => {
                          const sick = isAway(state, person.id, day);
                          const at = sick ? null : (state.roster[person.id]?.[day] ?? null);
                          return (
                            <button
                              key={day}
                              role="gridcell"
                              className={`cell ${sick ? "away" : at ? "" : "off"} ${open?.day === day ? "picked" : ""} ${
                                dayHot && dayHot.day === day ? (at === dayHot.place ? "hot" : "dim") : ""
                              }`}
                              style={at ? { ["--tone" as string]: colorOf(at) } : undefined}
                              disabled={sick || !planning}
                              data-tip={
                                sick
                                  ? `${person.name} is out sick`
                                  : `${person.name}, ${dayLabel(addDays(today, day))}: ${at ? placeName(at) : "off the floor"}. Click to change.`
                              }
                              onClick={() => setPicked(open?.day === day ? null : { personId: person.id, day })}
                            >
                              {sick ? "Sick" : at ? STATION_SHORT[baseOf(at)] : "Off"}
                              {!sick && at && isSecond(at) && <sup>2</sup>}
                            </button>
                          );
                        })}
                      </div>
                      <div className="chooser" {...away(!open)}>
                        <div>
                          <p>
                            Where does {person.name} work {wholeWeek ? "all week" : `on ${open ? dayLabel(addDays(today, open.day)).slice(0, 3) : ""}`}?
                          </p>
                          <div className="options">
                            {[
                              // A second machine is offered beside the first, to people trained on it.
                              ...person.abilities.flatMap((id): Place[] => (state.secondMachine === id ? [id, secondOf(id)] : [id])),
                              null
                            ].map((id) => (
                              <button
                                key={id ?? "off"}
                                className="btn quiet"
                                style={id ? { ["--tone" as string]: colorOf(id) } : undefined}
                                data-tip={id ? `Put ${person.name} at the ${placeName(id)}` : `${person.name} does not work on the floor`}
                                onClick={() => open && assign(person.id, open.day, id)}
                              >
                                {id ? <i /> : null}
                                {id ? placeName(id) : "Off the floor"}
                              </button>
                            ))}
                          </div>
                          <label className="check" data-tip="Change all five days at once, as Carbon’s “assign week” does.">
                            <input type="checkbox" checked={wholeWeek} onChange={(event) => setWholeWeek(event.target.checked)} />
                            The whole week <i className="info" aria-hidden="true">i</i>
                          </label>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
              {CREW.some((person) => (state.roster[person.id] ?? []).some((at) => at !== person.home)) && planning && (
                <button
                  className="btn quiet reset"
                  data-tip="Put every person back at their own station for all five days"
                  onClick={() => {
                    setPicked(null);
                    for (const person of CREW) {
                      if ((state.roster[person.id] ?? []).some((at) => at !== person.home)) {
                        play({ type: "assign", personId: person.id, day: "week", stationId: person.home });
                      }
                    }
                  }}
                >
                  Everyone back to their own station
                </button>
              )}

              <SecondMachine
                at={state.secondMachine ?? null}
                canEdit={planning}
                onChange={(stationId) => play({ type: "machine", stationId })}
              />

              <h2 className="sec">Hours at each station</h2>
              <p className="sec-note">Each day: hours of work, out of the hours someone is there.</p>
              {capacity.map((row) => {
                const used = row.hours > 0 ? row.booked / row.hours : 0;
                const full = row.later > 0.5 && (row.hours === 0 || used > 0.95);
                return (
                  <button
                    key={row.stationId}
                    className={`cap ${full ? "full" : ""}`}
                    data-tip={`${placeName(row.stationId)}: work for ${Math.round(row.booked)} of the ${Math.round(row.hours)} hours someone is there. ${Math.round(row.later)} hours of work do not fit this week.`}
                    onClick={() => floor.current?.focus(row.stationId)}
                  >
                    <span className="cap-name">
                      <i style={{ background: colorOf(row.stationId) }} />
                      {placeName(row.stationId)}
                    </span>
                    <span className="num">
                      <b>{Math.round(row.booked)}</b> of <Hours value={row.hours} whole />
                    </span>
                    <span className="dayload" role="img" aria-label={loadLabel(row)}>
                      {row.days.slice(0, row.days[5]!.hours > 0 ? 6 : 5).map((day, index) => {
                        const share = day.hours > 0 ? Math.min(1, day.booked / day.hours) : 0;
                        return (
                          <span
                            key={index}
                            className={day.hours === 0 ? "none" : share > 0.95 ? "full" : ""}
                            onClick={(event) => {
                              // A day bar goes to its station and shows who is there that day, up on the crew plan.
                              event.stopPropagation();
                              floor.current?.focus(row.stationId);
                              if (index < 5) setDayHot({ place: row.stationId, day: index });
                            }}
                            data-tip={
                              day.hours === 0
                                ? `${DAY_LETTER[index]}: nobody is at the ${placeName(row.stationId)}, so it makes nothing.`
                                : `${DAY_LETTER[index]}: ${duration(day.booked)} of work in the ${duration(day.hours)} someone is there.`
                            }
                          >
                            <i>
                              <u style={{ transform: `scaleY(${share.toFixed(3)})` }} />
                            </i>
                            <b>{day.hours === 0 ? "–" : `${Math.round(day.booked)}/${Math.round(day.hours)}`}</b>
                            <small>{DAY_LETTER[index]}</small>
                          </span>
                        );
                      })}
                    </span>
                    <small>
                      {row.hours === 0
                        ? "Nobody is assigned here this week"
                        : row.later > 0.5
                          ? `${duration(Math.round(row.later))} of work does not fit this week`
                          : used < 0.05
                            ? "No work for it this week"
                            : "All its work fits this week"}
                    </small>
                  </button>
                );
              })}
            </>
          )}
          {planTab === "jobs" && (<>
          <h2 className="sec">
            Floor queue <b>{state.scenario.jobs.length}</b>
          </h2>
          <p className="sec-note">The jobs you started, in the order the stations take them.</p>
          {state.scenario.jobs.length === 0 && <p className="empty">No jobs yet. Press Start job on a MAKE ticket.</p>}
          {queue.map((jobId, index) => {
            const job = state.scenario.jobs.find((j) => j.id === jobId);
            if (!job) return null;
            return (
              <article
                key={job.id}
                className={`row job ${job.deadlineType === "ASAP" ? "rush" : ""} ${glow(job.id)} ${linkedJobs.includes(job.id) ? "linked" : ""} ${
                  jobDrag && jobDrag !== job.id && jobOver === job.id ? "drop" : ""
                } ${jobDrag === job.id ? "lifted" : ""}`}
                data-tip={planning ? "Click to see its stations, or drag it onto a job due the same day to go before it." : "Click to see its stations."}
                draggable={planning}
                onDragStart={(event) => {
                  event.dataTransfer.setData("text/plain", job.id);
                  event.dataTransfer.effectAllowed = "move";
                  setJobDrag(job.id);
                }}
                onDragEnd={() => {
                  setJobDrag(null);
                  setJobOver(null);
                }}
                onDragOver={(event) => {
                  if (!jobDrag || jobDrag === job.id) return;
                  event.preventDefault();
                  setJobOver(job.id);
                }}
                onDrop={(event) => {
                  event.preventDefault();
                  const moving = jobDrag;
                  setJobDrag(null);
                  setJobOver(null);
                  if (moving) dropJob(moving, job.id);
                }}
                onClick={(event) => {
                  // A click on the row, not on one of its controls, shows where the job goes.
                  if ((event.target as HTMLElement).closest("button")) return;
                  for (const place of stationsOf(job.id)) floor.current?.ping(place);
                }}
              >
                <div className="line">
                  <b>
                    <span className="seq">{index + 1}</span>
                    <Qty n={job.quantity} name={itemName(job.itemId)} />
                  </b>
                  <span className="id">{/job \d+$/.exec(job.id)?.[0].replace("job", "Job") ?? job.id}</span>
                </div>
                {placeBefore &&
                  (() => {
                    const was = placeBefore.get(job.id);
                    if (was === index + 1) return null;
                    return (
                      <p className={`moved ${was === undefined || was > index + 1 ? "up" : "down"}`}>
                        {was === undefined
                          ? "New: your last change made this job"
                          : `Your last change moved it from ${nth(was)} to ${nth(index + 1)}`}
                      </p>
                    );
                  })()}
                <div className="line">
                  <span className="meta">
                    {/* A job with no deadline keeps its date in Carbon, but the date decides nothing, so it is not shown. */}
                    {job.deadlineType === "No Deadline"
                      ? DEADLINE_NAME[job.deadlineType]
                      : `${
                          !job.dueDate
                            ? "No due date"
                            : job.dueDate < today
                              ? `Overdue since ${dayLabel(job.dueDate).slice(4)}`
                              : job.dueDate === today
                                ? "Due today"
                                : `Due ${dayLabel(job.dueDate)}`
                        } · ${DEADLINE_NAME[job.deadlineType]}`}
                  </span>
                  {planning && (
                    <button className="act" aria-expanded={jobOpen === job.id} onClick={() => setJobOpen(jobOpen === job.id ? null : job.id)}>
                      {jobOpen === job.id ? "Done" : "Change"}
                    </button>
                  )}
                </div>
                {planning && jobOpen === job.id && (
                  <div className="pick" role="radiogroup" aria-label={`Deadline type of ${job.id}`}>
                    {DEADLINE_TYPES.map((type) => (
                      <button
                        key={type}
                        role="radio"
                        aria-checked={job.deadlineType === type}
                        className={job.deadlineType === type ? "on" : ""}
                        data-tip={DEADLINE_MEANS[type]}
                        onClick={() => {
                          if (job.deadlineType !== type) play({ type: "deadline", jobId: job.id, deadlineType: type });
                        }}
                      >
                        {DEADLINE_SHORT[type]}
                        {type === "ASAP" && job.deadlineType !== "ASAP" && <small>{money(RUSH_FEE)}</small>}
                      </button>
                    ))}
                  </div>
                )}
                {planning &&
                  jobOpen === job.id &&
                  (() => {
                    // Priority is offered only where Carbon would look at it: level on deadline type and due date.
                    const level = state.scenario.jobs.find(
                      (other) => other.id !== job.id && other.deadlineType === job.deadlineType && other.dueDate === job.dueDate
                    );
                    if (!level) return null;
                    return (
                      <div className="prio" data-tip={`Level with ${level.id}: the lower number goes first.`}>
                        <span>Priority <i className="info" aria-hidden="true">i</i></span>
                        <button
                          aria-label={`Priority ${job.priority - 1}: go earlier`}
                          disabled={job.priority <= 1}
                          onClick={() => play({ type: "priority", jobId: job.id, priority: job.priority - 1 })}
                        >
                          −
                        </button>
                        <b className="num">{job.priority}</b>
                        <button
                          aria-label={`Priority ${job.priority + 1}: go later`}
                          disabled={job.priority >= MAX_PRIORITY}
                          onClick={() => play({ type: "priority", jobId: job.id, priority: job.priority + 1 })}
                        >
                          +
                        </button>
                      </div>
                    );
                  })()}
                <p className="rule">
                  {(() => {
                    const rule = schedule.jobs.find((entry) => entry.jobId === job.id)?.decidedBy;
                    const before = queue[index - 1];
                    if (!rule || !before) return "First in line at every station it needs.";
                    return `Behind ${before}: ${QUEUE_RULE[rule] ?? "it was started later"}.`;
                  })()}
                </p>
              </article>
            );
          })}
        </>)}
        </div>
      </aside>

      <aside className="rail left paper" {...away(mode === "plan" || !panels)}>
        <div className="rail-head">
          <h1>{told ? `Week ${told.week + 1}, as it happens` : "The week"}</h1>
          {!playing && <p>Click a line to watch it happen.</p>}
        </div>
        {playing && status && (
          <section className="nowbox" aria-label="What is happening right now">
            <header>
              <small>Right now</small>
              <b>
                {dayLabel(msToDay(status.t))} · {clockOf(Math.floor(status.t / 900_000) * 900_000)}
              </b>
            </header>
            <ul>
              {lanes.map((id) => {
                const now = status.stations[id];
                if (!now) return null;
                return (
                  <li key={id}>
                    <button
                      className={`now-row ${now.state}`}
                      data-tip={`Look at the ${placeName(id)}`}
                      onClick={() => floor.current?.focus(id)}
                    >
                      <i />
                      <b>{placeName(id)}</b>
                      <span>{sayNow(now).head}</span>
                      {(now.state === "running" || now.state === "paused") && (
                        <span className="gauge">
                          <u style={{ transform: `scaleX(${now.share.toFixed(3)})` }} />
                        </span>
                      )}
                      {sayNow(now).why && <em>{sayNow(now).why}</em>}
                      {now.waiting.length > 0 && <em>Waiting here: {now.waiting.join(", ")}</em>}
                    </button>
                  </li>
                );
              })}
            </ul>
            <p className="next">
              {upcoming ? (
                <>
                  <small>Next</small>
                  <span className="num">
                    {dayLabel(msToDay(upcoming.at)).slice(0, 3)} {clockOf(upcoming.at)}{" "}
                  </span>
                  {upcoming.title}
                </>
              ) : (
                <>
                  <small>Next</small> The week closes
                </>
              )}
            </p>
          </section>
        )}
        <div className="rail-body">
          <ol className="beats">
            {beats.flatMap((beat, index) => {
              const row = (
              <li key={beat.key}>
                <button
                  className={`beat ${beat.tone} ${beat.minor ? "minor" : ""} ${latest?.key === beat.key ? "latest" : ""} ${index >= reached ? "future" : ""}`}
                  data-tip={playing ? "Jump to this moment" : "Watch the week from this moment"}
                  onClick={() => {
                    if (playing) floor.current?.seek(beat.at);
                    else if (report) {
                      // A replay shows the week again, not the Monday it began on.
                      setBefore(null);
                      watch(report, beat.at);
                    }
                    if (beat.where) floor.current?.focus(beat.where);
                  }}
                >
                  <time>
                    {dayLabel(msToDay(beat.at)).slice(0, 3)}
                    <br />
                    {clockOf(beat.at)}
                  </time>
                  <h3>{beat.title}</h3>
                  {beat.amount !== 0 ? (
                    <span className={`amt ${beat.amount > 0 ? "good" : "bad"}`}>{signed(beat.amount)}</span>
                  ) : (
                    <span />
                  )}
                  {beat.detail && <p>{beat.detail}</p>}
                </button>
              </li>
              );
              // The marker sits between what has happened and what is still to come.
              return playing && index === reached
                ? [
                    <li key="now" className="now-line">
                      <span>You are here</span>
                    </li>,
                    row
                  ]
                : [row];
            })}
            {playing && reached === beats.length && (
              <li key="now" className="now-line">
                <span>You are here</span>
              </li>
            )}
          </ol>
        </div>
      </aside>

      <footer className="deck" {...away(mode !== "plan")}>
        <section className="log paper" aria-label="What your last move changed">
          <div className="log-head">
            <span className="log-name">Your changes</span>
            {trail.steps.length === 0 ? (
              <span className="count">Each change you make this week is listed here</span>
            ) : (
              <ol className="steps" ref={stepsRef}>
                {Array.from({ length: trail.steps.length + 1 }, (_, i) => {
                  const told = i === 0 ? null : trail.steps[i - 1]!.said;
                  return (
                    <li key={i}>
                      <button
                        className={`${i === trail.at ? "at" : i < trail.at ? "past" : "undone"} ${told ? toneOf(told) : "plain"}`}
                        data-tip={
                          told
                            ? `${i > trail.at ? "Undone. Put back" : "Go to"} change ${i}: ${told.verb.toLowerCase()}, ${told.title}`
                            : "Go back to Monday morning, before any change"
                        }
                        aria-label={told ? `Change ${i}: ${told.verb}, ${told.title}` : "Start of the week"}
                        aria-current={i === trail.at ? "step" : undefined}
                        onClick={() => goTo(i)}
                      >
                        {told ? <b>{i}</b> : null}
                        <span>{told ? told.verb : "Start"}</span>
                      </button>
                    </li>
                  );
                })}
              </ol>
            )}
            <div className="log-acts">
              <button
                className="ib text"
                data-tip="Take back your last change. The plan and the floor go back with it. (←)"
                disabled={trail.at === 0}
                onClick={() => goTo(trail.at - 1)}
              >
                <IconBack />
                Undo
              </button>
              <button
                className="ib text"
                data-tip="Put back the change you undid (→)"
                disabled={trail.at === trail.steps.length}
                onClick={() => goTo(trail.at + 1)}
              >
                Redo
                <IconForward />
              </button>
            </div>
          </div>
          {step ? (
            <div className="log-body" key={`${trail.at}:${step.said.title}`}>
              <header className="log-title">
                <span className="verb chip">{step.said.verb}</span>
                <h2>{step.said.title}</h2>
                <span className="count">
                  Change {trail.at} of {trail.steps.length}
                </span>
              </header>
              {(step.said.because || (stepTab && planTab !== stepTab)) && (
                <div className="log-why">
                  {step.said.because && (
                    <p>
                      <b>Why the planner suggested it</b>
                      {step.said.because}
                    </p>
                  )}
                  {stepTab && planTab !== stepTab && (
                    <button className="act" data-tip="Open the page where this change shows" onClick={() => setPlanTab(stepTab)}>
                      Show it on the {stepTab === "jobs" ? "Jobs" : stepTab === "people" ? "People" : "Tickets"} page
                    </button>
                  )}
                </div>
              )}
              <section>
                <h3>What it changed</h3>
                <ul className="effects">
                  {step.said.effects.map((effect, i) => (
                    <li key={i} className={effect.tone} style={{ animationDelay: `${0.08 + i * 0.05}s` }}>
                      <i>{effect.tone === "good" ? <IconCheck /> : effect.tone === "bad" ? <IconAlert /> : <IconDot />}</i>
                      <span>{effect.label}</span>
                      <strong>
                        {effect.text}
                        {effect.was !== undefined && <small>was {effect.was}</small>}
                      </strong>
                    </li>
                  ))}
                </ul>
              </section>
              {step.said.lesson && (
                <section className="why">
                  <h3>The rule behind it</h3>
                  <Lesson key={step.said.lesson} text={step.said.lesson} />
                </section>
              )}
            </div>
          ) : (
            <div className="log-body solo" key={`start:${state.week}`}>
              <div>
                <span className="verb">{chaosText ? "This week" : `Monday, week ${weekNumber}`}</span>
                <h2>{chaosText ?? (dueNow.length > 0 ? `${dueNow.length} ${dueNow.length === 1 ? "thing" : "things"} to make or buy this week` : "Nothing to make or buy this week")}</h2>
                <p>{TIPS[state.week] ?? DEFAULT_TIP}</p>
              </div>
            </div>
          )}
          {refused && (
            <p className="refusal" key={refused}>
              {refused}
            </p>
          )}
        </section>
        <div className="dockbar paper">
          <div className="tokens">
            <small data-tip="Drag a shift onto a station, or click a station’s name on the floor">Overtime</small>
            <span className="token" data-tip="Drag onto a station: it also opens on Saturday this week" {...drag("shift", "saturday")}>
              <IconGrip />
              Saturday <b>{money(OVERTIME_FEE.saturday)}</b>
            </span>
            <span className="token" data-tip="Drag onto a station: it stays open until 22:00 on weekdays this week" {...drag("shift", "evening")}>
              <IconGrip />
              Evenings <b>{money(OVERTIME_FEE.evening)}</b>
            </span>
          </div>
          <div className="go-side">
            <div className="fees">
              {dueNow.length > 0 ? (
                <button className="warn" data-tip="Open the Tickets page to do them" onClick={() => setPlanTab("materials")}>
                  {dueNow.length} {dueNow.length === 1 ? "ticket" : "tickets"} not done yet
                </button>
              ) : shortOfCrew.length > 0 ? (
                <button className="warn" data-tip="Open the People page to assign someone" onClick={() => setPlanTab("people")}>
                  {placeName(shortOfCrew[0]!)} short of crew
                </button>
              ) : (
                <span>Extra costs this week</span>
              )}
              <b>
                {(dueNow.length > 0 || shortOfCrew.length > 0) && <small>Extra costs</small>}
                {money(fees)}
              </b>
            </div>
            <button
              className="btn go"
              data-tip="Runs the week with your plan, as Carbon would schedule it. A week that has run cannot be undone."
              onClick={run}
            >
              Run the week
              <IconPlay />
            </button>
          </div>
        </div>
      </footer>

      <footer className="transport paper" {...away(mode !== "play")}>
        <button
          className="ib"
          aria-label={paused ? "Play" : "Pause"}
          data-tip={paused ? "Play (space)" : "Pause (space)"}
          onClick={() => setPaused((on) => !on)}
        >
          {paused ? <IconPlay /> : <IconPause />}
        </button>
        <div className="lane-names" aria-hidden="true" style={{ ["--lanes" as string]: lanes.length }}>
          {lanes.map((id) => (
            <span key={id}>{placeName(id)}</span>
          ))}
        </div>
        <div
          className={`timeline ${scrubbing ? "scrubbing" : ""}`}
          aria-label="The week: drag to move back and forth"
          onPointerDown={(event) => {
            event.currentTarget.setPointerCapture(event.pointerId);
            setScrubbing(true);
            scrub(event);
          }}
          onPointerMove={(event) => {
            if (scrubbing) scrub(event);
          }}
          onPointerUp={() => setScrubbing(false)}
          onPointerCancel={() => setScrubbing(false)}
        >
          <div className="dots">
            {range &&
              beats
                .filter((beat) => !beat.minor)
                .map((beat) => (
                  <span
                    key={beat.key}
                    className={`mark-dot ${beat.tone} ${beats.indexOf(beat) < reached ? "seen" : ""}`}
                    style={{ left: `${at(beat.at)}%` }}
                  />
                ))}
          </div>
          <div className="lanes">
            {range &&
              playing &&
              lanes.map((id) => {
                const place = (from: number, to: number) => ({
                  left: `${at(from)}%`,
                  width: `${Math.max(0, at(to) - at(from))}%`
                });
                const windows = playing.openHours[id] ?? [];
                return (
                  <div key={id} className="lane">
                    {windows.map((open) => (
                      <i key={open.start} className="open" style={place(open.start, open.end)} />
                    ))}
                    {playing.down?.stationId === id && (
                      <i
                        className="broken"
                        data-tip={`${placeName(id)}: broken until ${dayLabel(msToDay(playing.down.until))}`}
                        style={place(range.start, playing.down.until)}
                      />
                    )}
                    {playing.slots
                      .filter((slot) => slot.stationId === id)
                      .flatMap((slot) =>
                        // A step that runs over a night is drawn only in the hours the station is open.
                        windows
                          .filter((open) => open.end > slot.start && open.start < slot.end)
                          .map((open) => (
                            <b
                              key={`${slot.operationId}:${open.start}`}
                              data-tip={`${slot.jobId} · ${slot.name} on the ${placeName(id)}, ${dayLabel(msToDay(slot.start)).slice(0, 3)} ${clockOf(slot.start)} to ${dayLabel(msToDay(slot.end)).slice(0, 3)} ${clockOf(slot.end)}`}
                              style={{ ...place(Math.max(slot.start, open.start), Math.min(slot.end, open.end)), background: jobColor(slot.jobId) }}
                            >
                              {slot.jobId}
                            </b>
                          ))
                      )}
                  </div>
                );
              })}
            <u className="played" ref={progress} />
          </div>
          <div className="days">
            {range &&
              Array.from({ length: 7 }, (_, i) => dayToMs(msToDay(range.start)) + i * DAY_MS)
                .filter((day) => day < range.end)
                .map((day) => (
                  <span key={day} className="day" style={{ left: `${at(day)}%` }}>
                    {dayLabel(msToDay(day)).slice(0, 3)}
                  </span>
                ))}
          </div>
          <b className="thumb" ref={thumb} />
        </div>
        <div className="speeds">
          {SPEEDS.map((s) => (
            <button key={s} className={speed === s ? "on" : ""} data-tip={`Play at ${s === 0.5 ? "half" : `${s}×`} speed`} onClick={() => setSpeed(s)}>
              {s === 0.5 ? "½" : s}×
            </button>
          ))}
        </div>
        <button className="btn quiet big" data-tip="Stop watching and see what the week earned" onClick={() => setPlaying(null)}>
          Skip to result
        </button>
      </footer>

      <p className="hint">Drag to look around · scroll to zoom · right-drag to move</p>

      <section className="result paper" role="dialog" aria-label="Week result" {...away(mode !== "debrief")}>
        {report && (
          <>
            {state.phase === "over" ? (
              <>
                <div className="stars" aria-label={`${won} of 3 stars`}>
                  {[0, 1, 2].map((i) => (
                    <span key={i} className={i < won ? "won" : ""} style={{ animationDelay: `${0.3 + i * 0.18}s` }}>
                      ★
                    </span>
                  ))}
                </div>
                <h1>{state.week < RUN_WEEKS ? "The bank closed the shop" : "Eight weeks done"}</h1>
                <p className="headline">
                  Score <Count value={debrief ? total : 0} format={thousands} className="num" />: {money(state.cash)} cash and{" "}
                  {state.goodwill} goodwill.
                  {won < 3 && ` The next star is at ${thousands(STAR_SCORES[won]!)}.`}
                </p>
              </>
            ) : (
              <h1>Week {report.week + 1} result</h1>
            )}
            <div className="deltas">
              <div>
                <small>Cash</small>
                <strong className={report.cashAfter < report.cashBefore ? "bad" : "good"}>
                  {signed(report.cashAfter - report.cashBefore)}
                </strong>
                <span>
                  {money(report.cashBefore)} → {money(report.cashAfter)}
                </span>
              </div>
              <div>
                <small>Goodwill</small>
                <strong className={report.goodwillAfter < report.goodwillBefore ? "bad" : report.goodwillAfter > report.goodwillBefore ? "good" : ""}>
                  {report.goodwillAfter - report.goodwillBefore > 0 ? "+" : ""}
                  {report.goodwillAfter - report.goodwillBefore}
                </strong>
                <span>
                  {report.goodwillBefore} → {report.goodwillAfter}
                </span>
              </div>
            </div>
            <div className="verdict">
              <h3>{state.phase === "over" ? "What decided the last week" : "What decided this week"}</h3>
              <ol>
                {verdict.map((lesson, i) => (
                  <li key={lesson.title} className={lesson.tone} style={{ animationDelay: `${0.25 + i * 0.12}s` }}>
                    <i>{lesson.tone === "good" ? <IconCheck /> : lesson.tone === "note" ? <IconDot /> : <IconAlert />}</i>
                    <b>{lesson.title}</b>
                    <p>{lesson.why}</p>
                    {lesson.next && (
                      <p className="next">
                        <span>{state.phase === "over" ? "Next run" : "Next week"}</span>
                        {lesson.next}
                      </p>
                    )}
                  </li>
                ))}
              </ol>
            </div>
            <div className="loads">
              <h3>How busy each station was</h3>
              {loads.map((load) => (
                <div
                  key={load.stationId}
                  className={`load ${load.stationId === busiest.stationId && load.share >= 0.85 ? "tight" : ""}`}
                  data-tip={`${placeName(load.stationId)} worked ${Math.round(load.busy)} of the ${Math.round(load.open)} hours it was open.`}
                >
                  <span>{placeName(load.stationId)}</span>
                  <span className="gauge">
                    <u style={{ transform: `scaleX(${debrief ? load.share.toFixed(3) : 0})` }} />
                  </span>
                  <span className="num">{Math.round(load.share * 100)}%</span>
                </div>
              ))}
              <p>
                {busiest.share >= 0.85
                  ? `The ${placeName(busiest.stationId)} was full all week. It is what slows the whole shop down. Extra hours help there and nowhere else.`
                  : busiest.share > 0
                    ? "No station was full, so a lack of hours is not what held work back this week."
                    : "Nothing was made. Press Start job on MAKE tickets."}
              </p>
            </div>
            <div className="actions">
              {state.phase === "over" ? (
                <>
                  <button
                    className="btn quiet big"
                    onClick={() => {
                      void navigator.clipboard?.writeText(window.location.href);
                    }}
                  >
                    Copy link
                  </button>
                  <button className="btn quiet big" onClick={() => newRun(state.seed)}>
                    Replay seed {state.seed}
                  </button>
                  <button className="btn big" onClick={() => newRun(randomSeed())}>
                    New run
                  </button>
                </>
              ) : (
                <>
                  <button
                    className="btn quiet big"
                    onClick={() => {
                      setBefore(null);
                      watch(report);
                    }}
                  >
                    Watch again
                  </button>
                  <button
                    className="btn big"
                    onClick={() => {
                      setTrail({ base: state, steps: [], at: 0 });
                      setSaved({ state, view: "plan" });
                    }}
                  >
                    Plan week {state.week + 1}
                  </button>
                </>
              )}
            </div>
          </>
        )}
      </section>

      {coachShown && guide !== null && (
        <Coach
          at={guide}
          done={coachDone}
          onNext={() => setGuide(guide + 1)}
          onBack={guide > 0 && COACH[guide - 1]!.when === mode ? () => setGuide(guide - 1) : null}
          onClose={closeGuide}
        />
      )}

      <div className={`scrim ${words ? "open" : ""}`} {...away(!words)} onClick={() => setWords(false)}>
        <div className="ask words paper" role="dialog" aria-label="Words used in the game" onClick={(event) => event.stopPropagation()}>
          <h1>Words used here</h1>
          <p>Each word in one sentence. Carbon uses the same words.</p>
          <dl>
            {WORDS.map(([word, meaning]) => (
              <div key={word}>
                <dt>{word}</dt>
                <dd>{meaning}</dd>
              </div>
            ))}
          </dl>
          <div className="actions">
            <button className="btn big" onClick={() => setWords(false)}>
              Close
            </button>
          </div>
        </div>
      </div>
      <div className={`scrim ${productOpen ? "open" : ""}`} {...away(!productOpen)} onClick={() => setProductOpen(false)}>
        {page && (
          <div className="ask product paper" role="dialog" aria-label={`Product page: ${page.name}`} onClick={(event) => event.stopPropagation()}>
            <header>
              <div>
                <small>Product</small>
                <h1>{page.name}</h1>
              </div>
              <div className="tabs" role="tablist" aria-label="Products">
                {SELLABLE.map((id) => (
                  <button key={id} role="tab" aria-selected={shownProduct === id} className={shownProduct === id ? "on" : ""} onClick={() => setShownProduct(id)}>
                    {itemName(id)}
                  </button>
                ))}
              </div>
            </header>
            <div className="product-body" key={page.itemId}>
              <section className="product-left">
                <BikeDrawing cargo={page.itemId === "cargo-bike"} />
                <dl className="facts">
                  <div data-tip="What a customer pays for one, before any late fee">
                    <dt>Sells for <i className="info" aria-hidden="true">i</i></dt>
                    <dd className="num">{money(page.price)}</dd>
                  </div>
                  <div data-tip="The parts you buy for one: the made parts are opened up into what they are made of">
                    <dt>Bought parts <i className="info" aria-hidden="true">i</i></dt>
                    <dd className="num">{money(page.boughtCost)}</dd>
                  </div>
                  <div data-tip="Hours of work in one, the made parts included. Setup is extra, once for each job.">
                    <dt>Work in one <i className="info" aria-hidden="true">i</i></dt>
                    <dd className="num"><Hours value={page.workHours} /></dd>
                  </div>
                  <div data-tip="The time of every item, added up">
                    <dt>Total lead time <i className="info" aria-hidden="true">i</i></dt>
                    <dd className="num">
                      <Days value={page.boughtDays + SHIPPING_DAYS} /> <i>+</i> <Hours value={page.workHours} />
                    </dd>
                  </div>
                </dl>
                <h2>Hours at each station, for one</h2>
                <ul className="bars">
                  {page.byStation.map((entry) => {
                    const most = Math.max(...page.byStation.map((other) => other.hours));
                    return (
                      <li key={entry.station} className={entry.hours === most ? "most" : ""}>
                        <span>{entry.station}</span>
                        <i>
                          <b style={{ transform: `scaleX(${entry.hours / most})` }} />
                        </i>
                        <span className="num"><Hours value={entry.hours} /></span>
                      </li>
                    );
                  })}
                </ul>
                <p className="note">
                  The station with the most hours fills first. Plus {hours(page.setupHours)} of setup at the Paint Booth, once for each job
                  that is painted.
                </p>
              </section>
              <section className="product-right">
                <h2>What goes into one</h2>
                <p className="note">
                  The bill of material, opened up level by level. Under each made part are its steps in order, each with its station: the bill of process.
                </p>
                <ul className="tree">
                  <ProductRow node={page.tree} depth={0} />
                </ul>
              </section>
              <section className="product-wide">
                <h2>Time for each item, for one {page.name.toLowerCase()}</h2>
                <table className="times">
                  <thead>
                    <tr>
                      <th>Item</th>
                      <th>How you get it</th>
                      <th>Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {page.times.map((entry) => (
                      <tr key={entry.itemId}>
                        <td>
                          <Qty n={entry.quantity} name={entry.name} />
                        </td>
                        <td>{entry.source === "Buy" ? "Bought: wait for delivery" : "Made here: hours of work"}</td>
                        <td className="num">{entry.source === "Buy" ? <Days value={entry.days} /> : <Hours value={entry.hours} />}</td>
                      </tr>
                    ))}
                    <tr>
                      <td>Shipping</td>
                      <td>Leaves on the due day</td>
                      <td className="num">{SHIPPING_DAYS === 0 ? <span className="same">Same day</span> : <Days value={SHIPPING_DAYS} />}</td>
                    </tr>
                  </tbody>
                  <tfoot>
                    <tr>
                      <th colSpan={2}>Total lead time</th>
                      <td className="num">
                        <Days value={page.boughtDays + SHIPPING_DAYS} /> <i>+</i> <Hours value={page.workHours} />
                      </td>
                    </tr>
                  </tfoot>
                </table>
              </section>
            </div>
            <div className="actions">
              <button className="btn big" onClick={() => setProductOpen(false)}>
                Close
              </button>
            </div>
          </div>
        )}
      </div>
      <Tips />

      <div className={`scrim ${asking ? "open" : ""}`} {...away(!asking)} onClick={() => setAsking(false)}>
        <div className="ask paper" role="alertdialog" aria-label="Start a new run" onClick={(event) => event.stopPropagation()}>
          <h1>Start a new run?</h1>
          <p>This run will be lost. A new shop opens with new customers.</p>
          <div className="actions">
            <button className="btn quiet big" onClick={() => setAsking(false)}>
              Keep playing
            </button>
            <button className="btn big" onClick={() => newRun(randomSeed())}>
              New run
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
