// SPDX-License-Identifier: AGPL-3.0-only
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { playRange } from "../../floor/playback.ts";
import { stationsAt, timeAxis, type Beat, type Midweek, type StationNow, weekStory } from "../../floor/story.ts";
import { addDays, dayLabel, msToDay } from "../../game/dates.ts";
import { advanceWeek } from "../../game/game.ts";
import { ghostWeek } from "../../game/ghost.ts";
import { stopTheClock, type MidweekMove } from "../../game/midweek.ts";
import type { WeekReport } from "../../game/types.ts";
import { PERSON_NAME, STATION_NAME, placeName } from "../../game/world.ts";
import { sound } from "../../sound/sound.ts";
import { flyCoins } from "../common/coins.ts";
import { clockOf } from "../common/format.ts";
import { JOB_COLORS } from "../common/stations.ts";
import { CLOCK_STOPS } from "../week/StopClock.tsx";
import type { CustomerCalls } from "./useCustomerCalls.tsx";
import type { Game } from "./useGame.ts";
import type { PlanData } from "./usePlanData.ts";
import type { View } from "./useView.ts";

/** A week as it plays: the clock, what has happened so far, stopping the clock, and starting the week. */
export function usePlayback(game: Game, data: PlanData, calls: CustomerCalls, view: View) {
  const {
    before,
    debrief,
    floor,
    monday,
    planning,
    playing,
    report,
    saved,
    setBefore,
    setPlaying,
    setRefused,
    setSaved,
    setTrail,
    state,
    trail
  } = game;
  const { dueNow } = data;
  const { ring, setCall } = calls;
  const { setJobOpen, setPicked } = view;
  const [speed, setSpeed] = useState(1);
  const [paused, setPaused] = useState(false);
  const [scrubbing, setScrubbing] = useState(false);
  const [seen, setSeen] = useState(0);
  // What every station is doing at the instant on screen, while a week plays.
  const [status, setStatus] = useState<{ t: number; stations: Record<string, StationNow> } | null>(null);
  /** Stops of the clock left this week, and whether it is stopped now. */
  const [stops, setStops] = useState(CLOCK_STOPS);
  const [stopped, setStopped] = useState(false);
  /** What the last stop of the clock changed, shown for a moment as the week plays on. */
  const [stopSaid, setStopSaid] = useState<{ title: string; effect: string; tone: "good" | "bad" | "plain" } | null>(
    null
  );
  useEffect(() => {
    if (!stopSaid) return;
    const timer = setTimeout(() => setStopSaid(null), 9000);
    return () => clearTimeout(timer);
  }, [stopSaid]);
  const clock = useRef<HTMLSpanElement>(null);
  const progress = useRef<HTMLElement>(null);
  const thumb = useRef<HTMLElement>(null);
  const now = useRef(0);
  const pendingSeek = useRef<number | null>(null);
  const range = useMemo(() => (playing ? playRange(playing) : null), [playing]);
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
    // A customer still on the phone about a new order hangs up: the week's own calls come next.
    setCall(null);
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

  return {
    at,
    banner,
    beats,
    canStop,
    cash,
    clock,
    hop,
    jobColor,
    latest,
    onDone,
    onTime,
    paused,
    progress,
    range,
    reached,
    run,
    scrub,
    scrubbing,
    setPaused,
    setScrubbing,
    setSpeed,
    setStopped,
    slowAt,
    speed,
    status,
    stopSaid,
    stopped,
    stops,
    thumb,
    told,
    upcoming,
    useStop,
    watch
  };
}

export type Playback = ReturnType<typeof usePlayback>;
