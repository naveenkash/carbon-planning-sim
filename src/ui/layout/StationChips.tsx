// SPDX-License-Identifier: AGPL-3.0-only
import { OVERTIME_FEE } from "../../game/economy.ts";
import type { Overtime } from "../../game/types.ts";
import { STATIONS, STATION_NAME } from "../../game/world.ts";
import { money } from "../common/format.ts";
import { IconPlus } from "../common/icons.tsx";
import { Hours } from "../common/Value.tsx";
import { useScreen } from "../screen/screen.tsx";
import { sayNow } from "../week/sayNow.ts";

export function StationChips() {
  const { dragOver, floor, menu, onDrop, openHours, planning, playing, setDragOver, setMenu, setShift, state, status } =
    useScreen();
  return (
    <nav className="stations" aria-label="Stations">
      {STATIONS.map((id) => {
        const shift = state.overtime[id];
        const hours = openHours(id);
        const choices: { shift: Overtime | null; name: string; note: string; price: string }[] = [
          { shift: null, name: "Normal hours", note: "Monday to Friday, 08:00 to 16:00", price: "Free" },
          {
            shift: "saturday",
            name: "Add a Saturday",
            note: "8 more hours this week",
            price: money(OVERTIME_FEE.saturday)
          },
          {
            shift: "evening",
            name: "Add evenings",
            note: "Open until 22:00 every weekday",
            price: money(OVERTIME_FEE.evening)
          }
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
                  <u
                    style={{
                      scale: `${status?.stations[id]?.state === "running" ? status.stations[id]!.share.toFixed(3) : 0} 1`
                    }}
                  />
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
  );
}
