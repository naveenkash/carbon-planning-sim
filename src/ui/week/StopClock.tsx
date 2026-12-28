// SPDX-License-Identifier: AGPL-3.0-only
import { useState } from "react";
import { addDays, dayLabel, daysBetween, msToDay } from "../../game/dates.ts";
import { EXPEDITE_FEE, OVERTIME_FEE } from "../../game/economy.ts";
import { abilitiesOf, isAway } from "../../game/game.ts";
import type { MidweekMove } from "../../game/midweek.ts";
import type { GameState } from "../../game/types.ts";
import { CREW, type PersonId, type Place, placeName, secondOf, STATION_NAME, STATIONS } from "../../game/world.ts";
import { Qty } from "../common/Value.tsx";
import "./stopclock.css";

/** How many times a week the clock can be stopped. */
export const CLOCK_STOPS = 3;

const WAYS = [
  ["assign", "Move a person"],
  ["saturday", "Add a Saturday"],
  ["expedite", "Deliver sooner"]
] as const;
type Way = (typeof WAYS)[number][0];

/**
 * The card that opens when the clock is stopped in the middle of a week: one change, and the week plays on.
 * What has already happened stays as it was; the game refuses a change that would rewrite it.
 */
export function StopClock({
  weekStart,
  at,
  left,
  clock,
  nameOf,
  onUse,
  onClose
}: {
  /** The week as it was planned on Monday. */
  weekStart: GameState;
  /** The instant the clock stopped. */
  at: number;
  /** Stops left this week, this one included. */
  left: number;
  /** The stopped time, as the page writes it. */
  clock: string;
  nameOf: (itemId: string) => string;
  /** Makes the change. Returns why not, or null when it was made. */
  onUse: (move: MidweekMove) => string | null;
  onClose: () => void;
}) {
  const [way, setWay] = useState<Way>("assign");
  const [who, setWho] = useState<PersonId | null>(null);
  const [refused, setRefused] = useState<string | null>(null);
  const today = msToDay(at);
  /** Tomorrow's place in the week: 0 is Monday. */
  const next = daysBetween(weekStart.scenario.today, today) + 1;
  const use = (move: MidweekMove) => setRefused(onUse(move));
  const trucks = weekStart.scenario.purchaseOrders.filter(
    (po) => po.dueDate > addDays(today, 1) && weekStart.expeditedThisWeek[po.id] === undefined
  );
  /** A supplier brings a truck in sooner only once. */
  const usedUp = (poId: string) => weekStart.expeditedEver.includes(poId);
  const person = CREW.find((one) => one.id === who) ?? null;
  const places: Place[] = person
    ? abilitiesOf(weekStart, person.id).flatMap((id) => (weekStart.secondMachine === id ? [id, secondOf(id)] : [id]))
    : [];

  return (
    <section className="stop paper" aria-label="Clock stopped">
      <header>
        <b>Clock stopped</b>
        <span className="num">{clock}</span>
        <span
          className="stop-left"
          data-tip={`You can stop the clock ${CLOCK_STOPS} times a week. A stop is used only when you make a change.`}
        >
          {Array.from({ length: CLOCK_STOPS }, (_, index) => (
            <i key={index} className={index < left ? "on" : ""} />
          ))}
        </span>
        <button className="act" onClick={onClose}>
          Play on
        </button>
      </header>
      <div className="pick stop-ways" role="tablist">
        {WAYS.map(([id, label]) => (
          <button
            key={id}
            role="tab"
            aria-selected={way === id}
            className={way === id ? "on" : ""}
            onClick={() => {
              setWay(id);
              setRefused(null);
            }}
          >
            {label}
          </button>
        ))}
      </div>

      {way === "assign" && (
        <div className="stop-body">
          <div className="stop-chips">
            {CREW.map((one) => {
              const away = next > 4 || isAway(weekStart, one.id, Math.min(4, next));
              const spot = weekStart.roster[one.id]?.[Math.min(4, next)] ?? null;
              return (
                <button
                  key={one.id}
                  className={`stop-chip ${who === one.id ? "on" : ""}`}
                  disabled={away}
                  onClick={() => setWho(one.id)}
                >
                  <b>{one.name}</b>
                  <small>{away ? "Away" : spot ? placeName(spot) : "Off the floor"}</small>
                </button>
              );
            })}
          </div>
          {person && (
            <div className="stop-chips to">
              <span>to the</span>
              {places.map((place) => (
                <button
                  key={place}
                  className="stop-chip go"
                  onClick={() => use({ type: "assign", personId: person.id, stationId: place })}
                >
                  <b>{placeName(place)}</b>
                </button>
              ))}
            </div>
          )}
          <p className="stop-note">
            {next > 4
              ? "No working day is left to change."
              : `From ${dayLabel(addDays(today, 1)).slice(0, 3)} to Friday of this week. Today stays as it is.`}
          </p>
        </div>
      )}

      {way === "saturday" && (
        <div className="stop-body">
          <div className="stop-chips">
            {STATIONS.map((id) =>
              weekStart.overtime[id] ? (
                // Not a button: it cannot be pressed, and says why when pointed at.
                <span
                  key={id}
                  className="stop-chip off"
                  data-tip={`The ${STATION_NAME[id]} already has ${weekStart.overtime[id] === "saturday" ? "its Saturday" : "evenings"} this week. A station takes one of the two.`}
                >
                  <b>{STATION_NAME[id]}</b>
                  <small>{weekStart.overtime[id] === "saturday" ? "Has its Saturday" : "Has evenings"}</small>
                </span>
              ) : (
                <button key={id} className="stop-chip go" onClick={() => use({ type: "saturday", stationId: id })}>
                  <b>{STATION_NAME[id]}</b>
                  <small>${OVERTIME_FEE.saturday}</small>
                </button>
              )
            )}
          </div>
          <p className="stop-note">8 more hours this Saturday, for work that will not fit by Friday.</p>
        </div>
      )}

      {way === "expedite" && (
        <div className="stop-body">
          <div className="stop-chips">
            {trucks.map((po) =>
              usedUp(po.id) ? (
                <span
                  key={po.id}
                  className="stop-chip off"
                  data-tip="The supplier has already brought this truck in sooner once, and does it only once."
                >
                  <b>
                    <Qty n={po.quantity} name={nameOf(po.itemId)} />
                  </b>
                  <small>
                    Arrives {dayLabel(po.dueDate).slice(0, 3)} {dayLabel(po.dueDate).slice(4)} · cannot come sooner
                  </small>
                </span>
              ) : (
                <button key={po.id} className="stop-chip go" onClick={() => use({ type: "expedite", poId: po.id })}>
                  <b>
                    <Qty n={po.quantity} name={nameOf(po.itemId)} />
                  </b>
                  <small>
                    Arrives {dayLabel(po.dueDate).slice(0, 3)} {dayLabel(po.dueDate).slice(4)} · ${EXPEDITE_FEE}
                  </small>
                </button>
              )
            )}
            {trucks.length === 0 && <p className="stop-note">No truck can come any sooner.</p>}
          </div>
          {trucks.some((po) => !usedUp(po.id)) && (
            <p className="stop-note">The supplier brings it up to a week sooner, but not before tomorrow.</p>
          )}
        </div>
      )}

      {refused && (
        <p className="refused" role="alert">
          {refused}
        </p>
      )}
    </section>
  );
}
