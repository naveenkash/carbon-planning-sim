// SPDX-License-Identifier: AGPL-3.0-only
import type { StationNow } from "../../floor/story.ts";
import { dayLabel, msToDay } from "../../game/dates.ts";
import { placeName } from "../../game/world.ts";
import { clockOf } from "../common/format.ts";

/** A station's state in a few words: a headline, and a line that says why or what comes next. */
export const sayNow = (now: StationNow): { head: string; why: string; short: string } => {
  const until = (at: number | null) =>
    at === null ? "next week" : `${dayLabel(msToDay(at)).slice(0, 3)} ${clockOf(at)}`;
  const next = now.next
    ? `Next: ${now.next.jobId} at ${until(now.next.at)}${
        now.next.from ? `. It is on the ${placeName(now.next.from)} now` : ""
      }`
    : "Done for the week";
  const hands =
    now.crew.length === 0
      ? ""
      : now.crew.length === 1
        ? `${now.crew[0]} is on it`
        : `${now.crew.join(" and ")} share it`;
  if (now.state === "running") {
    return { head: `${now.jobId} · ${now.step}`, why: hands, short: `${now.jobId} ${Math.round(now.share * 100)}%` };
  }
  if (now.state === "unstaffed") {
    return { head: "Nobody here", why: "No one is assigned today, so it makes nothing", short: "no crew" };
  }
  if (now.state === "paused") {
    return {
      head: `${now.jobId} · ${now.step}`,
      why: `Shift over. Goes on ${until(now.opensAt)}`,
      short: `${now.jobId} stopped`
    };
  }
  if (now.state === "down") return { head: "Broken", why: `Repaired ${until(now.opensAt)}`, short: "broken" };
  if (now.state === "closed") {
    return {
      head: "Closed",
      why: now.opensAt === null ? "Does not open again this week" : `Opens ${until(now.opensAt)}`,
      short: "closed"
    };
  }
  return { head: now.crew.length > 0 ? `Free · ${now.crew.join(", ")}` : "Free", why: next, short: "free" };
};
