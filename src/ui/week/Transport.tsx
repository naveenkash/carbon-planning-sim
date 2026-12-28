// SPDX-License-Identifier: AGPL-3.0-only
import { DAY_MS, dayLabel, dayToMs, msToDay } from "../../game/dates.ts";
import { placeName } from "../../game/world.ts";
import { sound } from "../../sound/sound.ts";
import { away } from "../common/away.ts";
import { clockOf, hours, shortHours } from "../common/format.ts";
import { IconPause, IconPlay } from "../common/icons.tsx";
import { SPEEDS } from "../screen/constants.ts";
import { useScreen } from "../screen/screen.tsx";
import { CLOCK_STOPS } from "./StopClock.tsx";

export function Transport() {
  const {
    at,
    beats,
    canStop,
    jobColor,
    lanes,
    mode,
    paused,
    playing,
    progress,
    range,
    reached,
    scrub,
    scrubbing,
    setPaused,
    setPlaying,
    setScrubbing,
    setSpeed,
    setStopped,
    speed,
    stops,
    thumb
  } = useScreen();
  return (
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
                            data-tip={`${slot.jobId} · ${slot.name} on the ${placeName(id)}: ${dayLabel(msToDay(open.start)).slice(0, 3)} ${clockOf(Math.max(slot.start, open.start))} to ${clockOf(Math.min(slot.end, open.end))}, ${hours((Math.min(slot.end, open.end) - Math.max(slot.start, open.start)) / 3_600_000)}`}
                            style={{
                              ...place(Math.max(slot.start, open.start), Math.min(slot.end, open.end)),
                              background: jobColor(slot.jobId)
                            }}
                          >
                            {/* Short enough to read on a one-day bar; the tip has the whole name. */}
                            <span>{slot.jobId.replace(" job ", " ")}</span>
                            {/* How long the station works on it that day. */}
                            <em>
                              {shortHours(
                                (Math.min(slot.end, open.end) - Math.max(slot.start, open.start)) / 3_600_000
                              )}
                            </em>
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
          <button
            key={s}
            className={speed === s ? "on" : ""}
            data-tip={`Play at ${s === 0.5 ? "half" : `${s}×`} speed`}
            onClick={() => setSpeed(s)}
          >
            {s === 0.5 ? "½" : s}×
          </button>
        ))}
      </div>
      <button
        className="btn quiet big stopper"
        disabled={!canStop}
        data-tip={
          stops === 0
            ? "You have used all three stops this week."
            : "Freeze the week and make one change: move a person, add a Saturday or rush a truck."
        }
        onClick={() => {
          sound.play("stop");
          setPaused(true);
          setStopped(true);
        }}
      >
        Stop the clock
        <span className="stop-left">
          {Array.from({ length: CLOCK_STOPS }, (_, index) => (
            <i key={index} className={index < stops ? "on" : ""} />
          ))}
        </span>
      </button>
      <button
        className="btn quiet big"
        data-tip="Stop watching and see what the week earned"
        onClick={() => setPlaying(null)}
      >
        Skip to result
      </button>
    </footer>
  );
}
