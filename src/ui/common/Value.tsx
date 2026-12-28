// SPDX-License-Identifier: AGPL-3.0-only
// Amounts, drawn so they stand apart from the words round them: a count sits in
// a small plate before the name of the thing, and a time shows its hours and
// minutes as heavy figures with light units.
import { hoursAndMinutes } from "../../game/words.ts";

/** How many of an item: the item's name, then a plate that says "QTY: n". */
export function Qty({ n, name }: { n: number; name: string }) {
  return (
    <span className="count">
      {name}
      <span className="count-n" aria-label={`quantity ${n}`}>
        <small>QTY:</small>
        {n}
      </span>
    </span>
  );
}

/** A length of time in hours and minutes. `whole` shows hours only, for a figure that is always whole. */
export function Hours({ value, whole = false }: { value: number; whole?: boolean }) {
  const { hours, minutes } = hoursAndMinutes(whole ? Math.round(value) : value);
  return (
    <span className="unit">
      {(hours > 0 || minutes === 0 || whole) && (
        <>
          <b>{hours}</b>
          <small>hr</small>
        </>
      )}
      {!whole && minutes > 0 && (
        <>
          <b>{minutes}</b>
          <small>min</small>
        </>
      )}
    </span>
  );
}

/** A number of days: a heavy figure and a light unit, like `Hours`. */
export function Days({ value }: { value: number }) {
  return (
    <span className="unit">
      <b>{value}</b>
      <small>{value === 1 ? "day" : "days"}</small>
    </span>
  );
}
