// SPDX-License-Identifier: AGPL-3.0-only
import { addDays, dayLabel } from "../../game/dates.ts";
import { abilitiesOf, isAway } from "../../game/game.ts";
import { duration } from "../../game/words.ts";
import { CREW, STATION_NAME, baseOf, isSecond, placeName, secondOf, type Place } from "../../game/world.ts";
import { away } from "../common/away.ts";
import { DAY_LETTER, STATION_SHORT, colorOf, loadLabel } from "../common/stations.ts";
import { Hours } from "../common/Value.tsx";
import { useScreen } from "../screen/screen.tsx";
import { SecondMachine } from "./SecondMachine.tsx";
import { Training } from "./Training.tsx";

export function PeopleTab() {
  const {
    assign,
    brokenOn,
    capacity,
    dayHot,
    floor,
    picked,
    planning,
    play,
    playAll,
    setDayHot,
    setPicked,
    setWholeWeek,
    spareAsk,
    state,
    today,
    wholeWeek
  } = useScreen();
  return (
    <>
      <h2 className="sec">Crew plan</h2>
      <p className="sec-note">A station makes nothing on a day with nobody at it. Click a day to move someone.</p>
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
                <span
                  className="who"
                  data-tip={`${person.name} is trained on the ${abilitiesOf(state, person.id)
                    .map((id) => STATION_NAME[id])
                    .join(" and the ")}.`}
                >
                  <b>{person.name}</b>
                  <small>
                    {abilitiesOf(state, person.id)
                      .map((id) => STATION_SHORT[id])
                      .join(" · ")}
                  </small>
                </span>
                {[0, 1, 2, 3, 4].map((day) => {
                  const sick = isAway(state, person.id, day);
                  const at = sick ? null : (state.roster[person.id]?.[day] ?? null);
                  const broken = at !== null && brokenOn(at, day);
                  return (
                    <button
                      key={day}
                      role="gridcell"
                      className={`cell ${sick ? "away" : at ? "" : "off"} ${broken ? "broken" : ""} ${open?.day === day ? "picked" : ""} ${
                        dayHot && dayHot.day === day ? (at === dayHot.place ? "hot" : "dim") : ""
                      }`}
                      style={at ? { ["--tone" as string]: colorOf(at) } : undefined}
                      disabled={sick || !planning}
                      data-tip={
                        sick
                          ? `${person.name} is out sick`
                          : broken
                            ? `${person.name}, ${dayLabel(addDays(today, day))}: the ${placeName(at!)} is broken that day, so nothing is made there. Click to change.`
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
                    Where does {person.name} work{" "}
                    {wholeWeek ? "all week" : `on ${open ? dayLabel(addDays(today, open.day)).slice(0, 3) : ""}`}?
                  </p>
                  <div className="options">
                    {[
                      // A second machine is offered beside the first, to people trained on it.
                      ...abilitiesOf(state, person.id).flatMap((id): Place[] =>
                        state.secondMachine === id ? [id, secondOf(id)] : [id]
                      ),
                      null
                    ].map((id) => (
                      <button
                        key={id ?? "off"}
                        className="btn quiet"
                        style={id ? { ["--tone" as string]: colorOf(id) } : undefined}
                        data-tip={
                          id
                            ? `Put ${person.name} at the ${placeName(id)}`
                            : `${person.name} does not work on the floor`
                        }
                        onClick={() => open && assign(person.id, open.day, id)}
                      >
                        {id ? <i /> : null}
                        {id ? placeName(id) : "Off the floor"}
                      </button>
                    ))}
                  </div>
                  <label className="check" data-tip="Change all five days at once, as Carbon’s “assign week” does.">
                    <input
                      type="checkbox"
                      checked={wholeWeek}
                      onChange={(event) => setWholeWeek(event.target.checked)}
                    />
                    The whole week{" "}
                    <i className="info" aria-hidden="true">
                      i
                    </i>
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
            playAll(
              CREW.filter((person) => (state.roster[person.id] ?? []).some((at) => at !== person.home)).map(
                (person) => ({
                  type: "assign" as const,
                  personId: person.id,
                  day: "week" as const,
                  stationId: person.home
                })
              )
            );
          }}
        >
          Everyone back to their own station
        </button>
      )}

      <SecondMachine
        ask={spareAsk}
        at={state.secondMachine ?? null}
        canEdit={planning}
        onChange={(stationId) => play({ type: "machine", stationId })}
      />

      <Training
        state={state}
        canEdit={planning}
        onTrain={(personId, stationId) => play({ type: "train", personId, stationId })}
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
            data-tip={`${placeName(row.stationId)}: work for ${Math.round(row.booked)} of the ${Math.round(row.hours)} hours someone is there.${row.later > 0.5 ? ` ${duration(Math.round(row.later))} more of its work comes after this week.` : ""}`}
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
                        ? brokenOn(row.stationId, index)
                          ? `${DAY_LETTER[index]}: the ${placeName(row.stationId)} is broken, so it makes nothing.`
                          : `${DAY_LETTER[index]}: nobody is at the ${placeName(row.stationId)}, so it makes nothing.`
                        : day.booked < 0.01
                          ? `${DAY_LETTER[index]}: no work for the ${duration(day.hours)} someone is there.`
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
                  ? `${duration(Math.round(row.later))} more comes after this week`
                  : used < 0.05
                    ? "No work for it this week"
                    : "All its work fits this week"}
            </small>
          </button>
        );
      })}
    </>
  );
}
