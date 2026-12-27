// SPDX-License-Identifier: AGPL-3.0-only
// How the game writes amounts: "5 City Bikes", "9 hr 15 min", "in 3 days".

/** Names that do not take a plain "s", and those that are the same for one and for many. */
const MANY: Record<string, string> = {
  "Cargo Box": "Cargo Boxes",
  "Sheet Metal": "Sheet Metal"
};

/** An item's name for `quantity` of it: "City Bike" for one, "City Bikes" for more. */
export function plural(name: string, quantity: number): string {
  if (quantity === 1) return name;
  return MANY[name] ?? (/(s|x|ch|sh)$/i.test(name) ? `${name}es` : `${name}s`);
}

/** A quantity of an item, as it is said: "5 City Bikes". */
export function count(quantity: number, name: string): string {
  return `${quantity} ${plural(name, quantity)}`;
}

/** Hours as whole hours and minutes, to the nearest minute. */
export function hoursAndMinutes(value: number): { hours: number; minutes: number } {
  const total = Math.round(Math.max(0, value) * 60);
  return { hours: Math.floor(total / 60), minutes: total % 60 };
}

/** A length of time, as it is said: "9 hr 15 min", "40 hr", "45 min". */
export function duration(value: number): string {
  const { hours, minutes } = hoursAndMinutes(value);
  if (hours === 0) return `${minutes} min`;
  return minutes === 0 ? `${hours} hr` : `${hours} hr ${minutes} min`;
}

/** The time left until a due day: "due today", "1 day left", "3 days left", "2 days late". */
export function daysAway(days: number): string {
  if (days === 0) return "due today";
  const n = Math.abs(days);
  return `${n} ${n === 1 ? "day" : "days"} ${days > 0 ? "left" : "late"}`;
}
