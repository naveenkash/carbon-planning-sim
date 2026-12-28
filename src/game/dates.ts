// SPDX-License-Identifier: AGPL-3.0-only
// Calendar-day arithmetic on "YYYY-MM-DD" strings. The plant runs on UTC, so
// a day is always 24 hours and Date.UTC is exact.

export const DAY_MS = 86_400_000;
export const HOUR_MS = 3_600_000;

export function dayToMs(day: string): number {
  const [y, m, d] = day.split("-").map(Number) as [number, number, number];
  return Date.UTC(y, m - 1, d);
}

export function msToDay(ms: number): string {
  return new Date(ms).toISOString().slice(0, 10);
}

export function addDays(day: string, days: number): string {
  return msToDay(dayToMs(day) + days * DAY_MS);
}

/** Whole days from `from` to `to`; negative when `to` is earlier. */
export function daysBetween(from: string, to: string): number {
  return Math.round((dayToMs(to) - dayToMs(from)) / DAY_MS);
}

const WEEKDAY = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** "Mon 11 Jan" for a day string. */
export function dayLabel(day: string): string {
  const date = new Date(dayToMs(day));
  return `${WEEKDAY[date.getUTCDay()]} ${date.getUTCDate()} ${MONTH[date.getUTCMonth()]}`;
}

/** "Mon 11 Jan 08:00" for an instant on the shop's clock. */
export function timeLabel(ms: number): string {
  const date = new Date(ms);
  const two = (value: number) => String(value).padStart(2, "0");
  return `${dayLabel(msToDay(ms))} ${two(date.getUTCHours())}:${two(date.getUTCMinutes())}`;
}
