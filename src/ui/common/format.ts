// SPDX-License-Identifier: AGPL-3.0-only
// Numbers and times as the screen writes them.
import { DAY_MS } from "../../game/dates.ts";
import { duration, hoursAndMinutes } from "../../game/words.ts";

export const money = (value: number) =>
  `${value < 0 ? "−" : ""}$${Math.abs(Math.round(value)).toLocaleString("en-US")}`;

export const signed = (value: number) => (value > 0 ? `+${money(value)}` : money(value));

export const whole = (value: number) => String(Math.round(value));

export const thousands = (value: number) => Math.round(value).toLocaleString("en-US");

export const clockOf = (t: number) => {
  const minutes = Math.floor((((t % DAY_MS) + DAY_MS) % DAY_MS) / 60_000);
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
};

export const hours = duration;

/** A length of time for a narrow bar: "8h", "5h 45m", "30m". */
export const shortHours = (value: number) => {
  const { hours: h, minutes: m } = hoursAndMinutes(value);
  return h === 0 ? `${m}m` : m === 0 ? `${h}h` : `${h}h ${m}m`;
};

export const nth = (n: number) =>
  `${n}${n % 100 >= 11 && n % 100 <= 13 ? "th" : (["th", "st", "nd", "rd"][n % 10] ?? "th")}`;
