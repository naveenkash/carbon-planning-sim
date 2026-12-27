// SPDX-License-Identifier: AGPL-3.0-only
import { forwardRef, useEffect, useImperativeHandle, useMemo, useRef, useState } from "react";
import { HOUR_MS } from "../game/dates.ts";
import type { WeekReport } from "../game/types.ts";
import type { BayStock } from "./bays.ts";
import { type Frame, frameAt, lineUp, playRange, type StationState } from "./playback.ts";
import { FloorScene } from "./Scene.ts";

const MODELS = `${import.meta.env.BASE_URL}models/`;
/** Game hours that pass in one real second: while there is something to watch, and while there is not. */
const WATCH_PACE = 1.5;
const SKIP_PACE = 18;
/** The pace around an event, and the game time before and after it that the pace holds. */
const EVENT_PACE = 0.7;
const LEAD_MS = 0.2 * HOUR_MS;
const LINGER_MS = 0.45 * HOUR_MS;
/** How long the floor keeps drawing after the last change, so everything has eased into place. */
const SETTLE_MS = 2500;
/** What the player does on the floor that changes the picture. */
const STIRS = ["pointermove", "pointerdown", "pointerup", "wheel", "keydown"] as const;
/** The time of day the floor shows between weeks: late morning light. */
const REST_HOUR = 10.5;

export type FloorHandle = {
  /** Jumps playback to an instant of the week. */
  seek: (t: number) => void;
  /** Glides the camera back to the whole floor. */
  home: () => void;
  /** Glides the camera to the warehouse corner. */
  warehouse: () => void;
  /** Glides the camera to one station or spot. */
  focus: (stationId: string) => void;
  /** Sends rings out from a station or spot. */
  ping: (where: string, tone?: "good" | "bad" | "plain") => void;
  /** The instants playback runs between, or null at rest. */
  range: () => { start: number; end: number } | null;
};

/** A job waiting on the floor before the week runs. */
export type Queued = { jobId: string; itemId: string; stationId: string };

type Props = {
  /** The week to play. Null shows the floor at rest. */
  report: WeekReport | null;
  /** The last week that ran: what it left on the floor is shown at rest. */
  still: WeekReport | null;
  /** A station to show as broken while the floor is at rest. */
  restDown: string | null;
  /** The jobs to show waiting at their first station while the floor is at rest. */
  queued: Queued[] | null;
  /** What stands in each warehouse bay. Null leaves the bays empty and unpainted. */
  stock: BayStock[] | null;
  /** A bay to light up, as if the pointer were on it. */
  hotBay: string | null;
  /** Called when the pointer moves onto a bay, or off them all. */
  onBay: (itemId: string | null) => void;
  /** Called when a bay is clicked. */
  onBayClick: (itemId: string) => void;
  /** What to call an item in a popup. */
  nameOf: (itemId: string) => string;
  speed: number;
  paused: boolean;
  /** People at each station while nothing plays: the crew plan for Monday. */
  crew: Record<string, number>;
  /** The station whose second machine stands in the spare bay, if any. */
  second: string | null;
  /** Instants worth slowing down for, so each event can be read as it happens. Sorted. */
  slowAt: number[];
  /** Called every frame of playback with the instant shown and the share of the week played. */
  onTime: (t: number, share: number) => void;
  onDone: () => void;
  children?: React.ReactNode;
};

/** The 3D workshop. It draws whatever `frameAt` says the floor looks like. */
export const Floor = forwardRef<FloorHandle, Props>(function Floor(
  { report, still, restDown, queued, stock, hotBay, onBay, onBayClick, crew, second, nameOf, speed, paused, slowAt, onTime, onDone, children },
  ref
) {
  const host = useRef<HTMLDivElement>(null);
  const overlay = useRef<HTMLDivElement>(null);
  const scene = useRef<FloorScene | null>(null);
  const [loaded, setLoaded] = useState(0);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  const range = useMemo(() => (report ? playRange(report) : null), [report]);
  const live = useRef({
    report,
    range,
    still,
    restDown,
    queued,
    stock,
    hotBay,
    onBay,
    onBayClick,
    nameOf,
    speed,
    paused,
    slowAt,
    crew,
    onTime,
    onDone,
    t: 0,
    pace: WATCH_PACE,
    done: true,
    snap: false,
    /** The floor is drawn until this time (ms), then rests until something changes. */
    awake: 0
  });
  // A change to what the floor shows wakes it, so the change is seen easing in.
  const shown = [still, restDown, queued, stock, hotBay, crew, paused, speed] as const;
  const before = useRef<readonly unknown[]>(shown);
  if (shown.some((value, index) => value !== before.current[index])) live.current.awake = performance.now() + SETTLE_MS;
  before.current = shown;
  Object.assign(live.current, { still, restDown, queued, stock, hotBay, onBay, onBayClick, crew, nameOf, speed, paused, slowAt, onTime, onDone });
  const wake = () => {
    live.current.awake = performance.now() + SETTLE_MS;
  };

  // The spare bay holds what is being shown: the week that is playing, or else the week being planned.
  useEffect(() => {
    scene.current?.setSecond(second);
    wake();
  }, [second, ready]);

  useEffect(() => {
    const now = live.current;
    now.report = report;
    now.range = range;
    now.t = report ? report.start : 0;
    now.pace = WATCH_PACE;
    now.done = !report;
    now.snap = true;
    now.awake = performance.now() + SETTLE_MS;
  }, [report, range]);

  useImperativeHandle(
    ref,
    () => ({
      seek: (t) => {
        const now = live.current;
        if (!now.range) return;
        now.t = Math.min(now.range.end, Math.max(now.range.start, t));
        // Dragged back from the end, the week plays on from there.
        if (now.done && now.t < now.range.end && now.report) now.done = false;
        now.snap = true;
        wake();
      },
      ping: (where, tone) => (wake(), scene.current?.ping(where, tone)),
      range: () => live.current.range,
      home: () => (wake(), scene.current?.home()),
      warehouse: () => (wake(), scene.current?.warehouse()),
      focus: (stationId) => (wake(), scene.current?.focus(stationId))
    }),
    []
  );

  useEffect(() => {
    let cancelled = false;
    let handle = 0;
    FloorScene.open(host.current!, overlay.current!, MODELS, (share) => {
      if (!cancelled) setLoaded(share);
    })
      .then((opened) => {
        if (cancelled) {
          opened.dispose();
          return;
        }
        scene.current = opened;
        opened.onBay = (itemId) => live.current.onBay(itemId);
        opened.onBayClick = (itemId) => live.current.onBayClick(itemId);
        setReady(true);
        wake();
        let before = performance.now();
        const tick = (time: number) => {
          handle = requestAnimationFrame(tick);
          // A tab that was in the background must not leap forward when it returns.
          const dt = Math.min(0.05, (time - before) / 1000);
          before = time;
          const now = live.current;
          // Nothing on a still floor changes, so it is not drawn again until something does.
          const playing = now.report !== null && now.range !== null && !now.done && !now.paused;
          if (opened.busy) now.awake = Math.max(now.awake, time + SETTLE_MS);
          if (!playing && time > now.awake) return;
          let frame: Frame;
          if (now.report && now.range && !now.done) {
            if (!now.paused) {
              const watching = now.range.spans.some((span) => now.t >= span.start && now.t < span.end);
              // The clock speeds through the hours nobody is at work, and eases between the two paces.
              // Around an event it slows to a walk, so what happened can be read before the next thing does.
              const near = now.slowAt.some((at) => now.t > at - LEAD_MS && now.t < at + LINGER_MS);
              const goal = near ? EVENT_PACE : watching ? WATCH_PACE : SKIP_PACE;
              now.pace += (goal - now.pace) * (1 - Math.exp(-2.5 * dt));
              now.t += now.pace * now.speed * dt * HOUR_MS;
            }
            if (!now.paused && now.t >= now.range.end) {
              now.t = now.range.end;
              now.done = true;
              now.onDone();
            }
            frame = frameAt(now.report, opened.layout, now.t);
            now.onTime(now.t, (now.t - now.range.start) / (now.range.end - now.range.start));
          } else {
            frame = atRest(now.still, opened, now.restDown, now.queued, now.crew);
          }
          opened.setStock(now.stock);
          opened.setHot(now.hotBay);
          opened.draw(frame, dt, now.snap);
          now.snap = false;
        };
        handle = requestAnimationFrame(tick);
      })
      .catch((error: unknown) => {
        if (!cancelled) setFailed(error instanceof Error ? error.message : String(error));
      });
    const stirred = () => wake();
    const within = host.current!;
    for (const type of STIRS) within.addEventListener(type, stirred, { passive: true });
    window.addEventListener("resize", stirred);
    return () => {
      cancelled = true;
      for (const type of STIRS) within.removeEventListener(type, stirred);
      window.removeEventListener("resize", stirred);
      cancelAnimationFrame(handle);
      scene.current?.dispose();
      scene.current = null;
    };
  }, []);

  return (
    <div className="floor" ref={host}>
      <div className="floor-overlay" ref={overlay}>
        {ready && children}
      </div>
      <div className={`floor-loading ${ready ? "gone" : ""}`} aria-hidden={ready}>
        {failed ? (
          <p>The floor could not load: {failed}</p>
        ) : (
          <>
            <p>Opening the workshop</p>
            <div className="meter">
              <i style={{ transform: `scaleX(${loaded})` }} />
            </div>
          </>
        )}
      </div>
    </div>
  );
});

/** The floor between weeks: daylight, machines waiting, and the carts last week left at them. */
function atRest(
  still: WeekReport | null,
  scene: FloorScene,
  down: string | null,
  queued: Queued[] | null,
  crew: Record<string, number>
): Frame {
  const stations: Record<string, StationState> = {};
  for (const id of Object.keys(scene.layout.stations)) stations[id] = id === down ? "down" : "idle";
  let actors = still
    ? frameAt(still, scene.layout, still.end).actors.filter((actor) => actor.prop !== "truck")
    : [];
  if (queued) {
    // While the week is planned, the floor shows the plan: every job at the station it starts on.
    const left = new Map(actors.map((actor) => [actor.key, actor]));
    actors = queued.flatMap((job, index) => {
      const key = `job:${job.jobId}`;
      const spot = scene.layout.stations[job.stationId];
      const kept = left.get(key);
      if (kept) return [kept];
      if (!spot) return [];
      const prop = scene.layout.props.includes(job.itemId) ? job.itemId : "frame";
      // New jobs stand behind what last week left there, in the order the station takes them.
      return [{ key, prop, x: spot.in[0], y: spot.in[1], alpha: 1, queue: job.stationId, rank: Number.MAX_SAFE_INTEGER - 1000 + index }];
    });
    lineUp(actors);
  }
  return { stations, crew, actors, night: 0, hour: REST_HOUR };
}
