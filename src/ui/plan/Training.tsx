// SPDX-License-Identifier: AGPL-3.0-only
import { useState } from "react";
import { TRAINING_FEE } from "../../game/economy.ts";
import { abilitiesOf } from "../../game/game.ts";
import type { GameState } from "../../game/types.ts";
import { CREW, PERSON_NAME, type PersonId, STATION_NAME, STATIONS, type StationId } from "../../game/world.ts";

/**
 * Teaching a person another station. Closed, it is one line that says who is learning what;
 * open, it asks who and then which station.
 */
export function Training({
  state,
  canEdit,
  onTrain
}: {
  state: GameState;
  canEdit: boolean;
  onTrain: (personId: PersonId, stationId: StationId) => void;
}) {
  const [open, setOpen] = useState(false);
  const [who, setWho] = useState<PersonId | null>(null);
  const learning = state.learning ?? [];
  const knows = who ? abilitiesOf(state, who) : [];
  const still = who
    ? STATIONS.filter(
        (id) => !knows.includes(id) && !learning.some((one) => one.personId === who && one.stationId === id)
      )
    : [];
  return (
    <div className={`reorder spare ${open ? "open" : ""}`}>
      <div className="reorder-line">
        <span data-tip="A person can work only at stations they are trained on. In Carbon these are the abilities of an employee.">
          Training{" "}
          <b>
            {learning.length > 0
              ? learning.map((one) => `${PERSON_NAME[one.personId]}: ${STATION_NAME[one.stationId]}`).join(", ")
              : "None"}
          </b>{" "}
          <i className="info" aria-hidden="true">
            i
          </i>
        </span>
        {canEdit && (
          <button className="act" aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? "Done" : "Teach"}
          </button>
        )}
      </div>
      {open && canEdit && (
        <div className="reorder-edit">
          <div className="pick" role="radiogroup" aria-label="Who learns">
            {CREW.map((person) => (
              <button
                key={person.id}
                role="radio"
                aria-checked={who === person.id}
                className={who === person.id ? "on" : ""}
                onClick={() => setWho(person.id)}
              >
                {person.name}
              </button>
            ))}
          </div>
          {who && still.length > 0 && (
            <div className="pick wide" aria-label="Which station">
              {still.map((id) => (
                <button
                  key={id}
                  data-tip={`Teach ${PERSON_NAME[who]} the ${STATION_NAME[id]}.`}
                  onClick={() => onTrain(who, id)}
                >
                  {STATION_NAME[id]}
                </button>
              ))}
            </div>
          )}
          <p className="spare-note">
            {!who
              ? "Pick who learns."
              : still.length === 0
                ? `${PERSON_NAME[who]} has nothing left to learn.`
                : `$${TRAINING_FEE}, once. ${PERSON_NAME[who]} can work there from next week.`}
          </p>
        </div>
      )}
    </div>
  );
}
