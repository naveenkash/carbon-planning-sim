// SPDX-License-Identifier: AGPL-3.0-only
import { dayLabel, msToDay } from "../../game/dates.ts";
import { placeName } from "../../game/world.ts";
import { away } from "../common/away.ts";
import { clockOf, signed } from "../common/format.ts";
import { useScreen } from "../screen/screen.tsx";
import { BeatTitle, BeatWork } from "./BeatLine.tsx";
import { sayNow } from "./sayNow.ts";

export function WeekRail() {
  const {
    beats,
    callCard,
    floor,
    lanes,
    latest,
    mode,
    panels,
    playing,
    reached,
    report,
    setBefore,
    status,
    told,
    upcoming,
    watch
  } = useScreen();
  return (
    <aside className="rail left paper" {...away(mode === "plan" || !panels)}>
      {mode !== "plan" && callCard}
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
                <BeatTitle beat={upcoming} />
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
                    <b>{dayLabel(msToDay(beat.at)).slice(0, 3)}</b>
                    {told && beat.at === told.start ? "start" : clockOf(beat.at)}
                  </time>
                  <h3>
                    <span>
                      <BeatTitle beat={beat} />
                    </span>
                  </h3>
                  {beat.amount !== 0 ? (
                    <span className={`amt ${beat.amount > 0 ? "good" : "bad"}`}>{signed(beat.amount)}</span>
                  ) : (
                    <span />
                  )}
                  {beat.work && <BeatWork work={beat.work} />}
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
  );
}
