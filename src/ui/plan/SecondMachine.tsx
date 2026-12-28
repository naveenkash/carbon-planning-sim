// SPDX-License-Identifier: AGPL-3.0-only
import { useEffect, useRef, useState } from "react";
import { MACHINE_RENT } from "../../game/economy.ts";
import { STATION_NAME, STATIONS, type StationId } from "../../game/world.ts";

/**
 * The spare bay on the floor: which station has a second machine in it.
 * Closed, it is one line; open, it offers the four stations.
 */
export function SecondMachine({
  at,
  ask,
  canEdit,
  onChange
}: {
  at: StationId | null;
  /** Goes up each time the empty bay on the floor is clicked: the choices open. */
  ask: number;
  canEdit: boolean;
  onChange: (stationId: StationId | null) => void;
}) {
  const [open, setOpen] = useState(false);
  const line = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (ask === 0 || !canEdit) return;
    setOpen(true);
    line.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [ask, canEdit]);
  return (
    <div ref={line} className={`reorder spare ${open ? "open" : ""}`}>
      <div className="reorder-line">
        <span data-tip="The floor has one spare bay. A second machine there runs another job at the same time.">
          Second machine <b>{at ? STATION_NAME[at] : "None"}</b>{" "}
          <i className="info" aria-hidden="true">
            i
          </i>
        </span>
        {canEdit && (
          <button className="act" aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? "Done" : at ? "Change" : "Add"}
          </button>
        )}
      </div>
      {open && canEdit && (
        <div className="reorder-edit">
          <div className="pick wide" role="radiogroup" aria-label="Second machine">
            {STATIONS.map((id) => (
              <button
                key={id}
                role="radio"
                aria-checked={at === id}
                className={at === id ? "on" : ""}
                data-tip={`Put a second ${STATION_NAME[id]} in the spare bay.`}
                onClick={() => at !== id && onChange(id)}
              >
                {STATION_NAME[id]}
              </button>
            ))}
          </div>
          <p className="spare-note">${MACHINE_RENT} a week. It needs a trained person at it.</p>
          {at && (
            <button
              className="act"
              data-tip="Send the machine back and stop paying its rent."
              onClick={() => onChange(null)}
            >
              Send it back
            </button>
          )}
        </div>
      )}
    </div>
  );
}
