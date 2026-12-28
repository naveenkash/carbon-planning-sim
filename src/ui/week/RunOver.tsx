// SPDX-License-Identifier: AGPL-3.0-only
import { STAR_SCORES } from "../../game/economy.ts";
import { RUN_WEEKS, placeName } from "../../game/world.ts";
import { Count } from "../common/Count.tsx";
import { money, signed, thousands } from "../common/format.ts";
import { IconAlert, IconCheck, IconDot } from "../common/icons.tsx";
import { useScreen } from "../screen/screen.tsx";
import { randomSeed } from "../screen/storage.ts";

export function RunOver() {
  const {
    busiest,
    debrief,
    loads,
    newRun,
    over,
    report,
    setBefore,
    setMonday,
    setSaved,
    setTrail,
    state,
    total,
    verdict,
    watch,
    won
  } = useScreen();
  if (!report) return null;
  return (
    <>
      {over ? (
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
          <strong
            className={
              report.goodwillAfter < report.goodwillBefore
                ? "bad"
                : report.goodwillAfter > report.goodwillBefore
                  ? "good"
                  : ""
            }
          >
            {report.goodwillAfter - report.goodwillBefore > 0 ? "+" : ""}
            {report.goodwillAfter - report.goodwillBefore}
          </strong>
          <span>
            {report.goodwillBefore} → {report.goodwillAfter}
          </span>
        </div>
      </div>
      <div className="verdict">
        <h3>{over ? "What decided the last week" : "What decided this week"}</h3>
        <ol>
          {verdict.map((lesson, i) => (
            <li key={lesson.title} className={lesson.tone} style={{ animationDelay: `${0.25 + i * 0.12}s` }}>
              <i>{lesson.tone === "good" ? <IconCheck /> : lesson.tone === "note" ? <IconDot /> : <IconAlert />}</i>
              <b>{lesson.title}</b>
              <p>{lesson.why}</p>
              {lesson.next && (
                <p className="next">
                  <span>{over ? "Next run" : "Next week"}</span>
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
        {over ? (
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
                setMonday(state);
                setSaved({ state, view: "plan" });
              }}
            >
              Plan week {state.week + 1}
            </button>
          </>
        )}
      </div>
    </>
  );
}
