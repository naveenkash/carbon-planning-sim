// SPDX-License-Identifier: AGPL-3.0-only
import { dayLabel } from "../../game/dates.ts";
import { RUN_WEEKS } from "../../game/world.ts";
import { sound } from "../../sound/sound.ts";
import { Count } from "../common/Count.tsx";
import { money, whole } from "../common/format.ts";
import { IconHome, IconPanels } from "../common/icons.tsx";
import { useScreen } from "../screen/screen.tsx";

export function TopBar() {
  const {
    cash,
    clock,
    floor,
    lateOrders,
    muted,
    playing,
    setAsking,
    setGuide,
    setMuted,
    setPanels,
    setProductOpen,
    setWords,
    state,
    today,
    weekNumber
  } = useScreen();
  return (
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
          <span
            className="late"
            data-tip="Orders past their due day. Each loses 10% of its price a day and is lost after 14 days."
          >
            {lateOrders} late
          </span>
        )}
        <div
          className="stat"
          data-tip="Money in the bank. Sales add to it; parts, overtime, fees and stock on the shelf take from it."
        >
          <small>
            Cash{" "}
            <i className="info" aria-hidden="true">
              i
            </i>
          </small>
          <Count value={cash} format={money} className={cash < 0 ? "bad" : ""} />
        </div>
        <div
          className="stat"
          data-tip="How much customers trust you, 0 to 100. On-time orders raise it; late, declined and lost orders lower it. It counts toward your score."
        >
          <small>
            Goodwill{" "}
            <i className="info" aria-hidden="true">
              i
            </i>
          </small>
          <Count value={state.goodwill} format={whole} />
        </div>
        <i className="sep" />
        <div className="tools">
          <button
            className="ib"
            aria-label="Reset the view"
            data-tip="Move the camera back to the whole floor"
            onClick={() => floor.current?.home()}
          >
            <IconHome />
          </button>
          <button
            className="ib"
            aria-label="Show or hide the panels"
            data-tip="Show or hide the panels (H)"
            onClick={() => setPanels((on) => !on)}
          >
            <IconPanels />
          </button>
          <button
            className="ib"
            aria-label={muted ? "Turn the sound on" : "Turn the sound off"}
            aria-pressed={!muted}
            data-tip={muted ? "Sound is off. Click to turn it on." : "Sound is on. Click to turn it off."}
            onClick={() => {
              sound.setMuted(!muted);
              setMuted(!muted);
            }}
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 16 16"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M2.5 6.2h2.3L8 3.4v9.2L4.8 9.8H2.5z" />
              {muted ? (
                <path d="M10.6 6.2l3 3.6m0-3.6l-3 3.6" />
              ) : (
                <path d="M10.4 5.6a3.4 3.4 0 010 4.8M12.2 3.9a5.8 5.8 0 010 8.2" />
              )}
            </svg>
          </button>
          <button
            className="ib text"
            data-tip="What you build: each bike's parts, stations and hours"
            onClick={() => setProductOpen(true)}
          >
            Products
          </button>
          <button className="ib text" data-tip="What the words in the game mean" onClick={() => setWords(true)}>
            Words
          </button>
          <button
            className="ib text"
            data-tip="Take the first-week tour again, one task at a time"
            onClick={() => setGuide(0)}
          >
            How to play
          </button>
          <button
            className="ib text"
            data-tip="Go back to week 1 of this shop, with the same customers and orders"
            onClick={() => setAsking("reset")}
          >
            Reset
          </button>
          <button className="ib text" data-tip="Give up this run and open a new shop" onClick={() => setAsking("new")}>
            New run
          </button>
        </div>
      </div>
    </header>
  );
}
