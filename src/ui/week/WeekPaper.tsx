// SPDX-License-Identifier: AGPL-3.0-only
import { dayLabel, msToDay } from "../../game/dates.ts";
import { placeName } from "../../game/world.ts";
import { IconAlert, IconCheck, IconDot } from "../common/icons.tsx";
import { useScreen } from "../screen/screen.tsx";
import { randomSeed } from "../screen/storage.ts";
import { Paper } from "./Paper.tsx";

export function WeekPaper() {
  const {
    busiest,
    debrief,
    loads,
    newRun,
    over,
    paperFacts,
    paperQuotes,
    report,
    setBefore,
    setSaved,
    setTrail,
    state,
    verdict,
    versus,
    watch
  } = useScreen();
  if (!report) return null;
  return (
    <Paper
      key={report.week}
      week={report.week + 1}
      dateLabel={dayLabel(msToDay(report.end - 1))}
      headline={verdict[0]?.title ?? report.headline}
      standfirst={verdict[0]?.why ?? ""}
      tone={verdict[0]?.tone === "good" ? "good" : verdict[0]?.tone === "bad" ? "bad" : "plain"}
      cash={{ before: report.cashBefore, after: report.cashAfter }}
      goodwill={{ before: report.goodwillBefore, after: report.goodwillAfter }}
      facts={paperFacts}
      versus={versus}
      quotes={paperQuotes}
      actions={
        <>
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
                  setSaved({ state, view: "plan" });
                }}
              >
                Plan week {state.week + 1}
              </button>
            </>
          )}
        </>
      }
    >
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
    </Paper>
  );
}
