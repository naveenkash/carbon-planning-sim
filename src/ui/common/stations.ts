// SPDX-License-Identifier: AGPL-3.0-only
// How stations, jobs, days and deadlines are named and coloured on every part of the screen.
import type { DeadlineType } from "@engine";
import { type StationCapacity } from "../../game/explain.ts";
import { baseOf, type StationId } from "../../game/world.ts";

/** Why a job runs behind the one before it, by the column Carbon's job order decided on. */
export const QUEUE_RULE: Record<string, string> = {
  deadlineType: "its deadline type comes later",
  dueDate: "it is due later",
  priority: "its priority number is higher",
  createdAt: "it was released later",
  id: "it was released later"
};

export const DEADLINE_SHORT: Record<DeadlineType, string> = {
  ASAP: "ASAP",
  "Hard Deadline": "Hard",
  "Soft Deadline": "Soft",
  "No Deadline": "None"
};

export const DAY_LETTER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

/** A station's week of load, read out day by day. */
export const loadLabel = (row: StationCapacity) =>
  row.days
    .map((day, index) =>
      day.hours === 0
        ? `${DAY_LETTER[index]}: nobody there`
        : `${DAY_LETTER[index]}: ${Math.round(day.booked)} of ${Math.round(day.hours)} hours`
    )
    .slice(0, row.days[5]!.hours > 0 ? 6 : 5)
    .join(", ");

export const STATION_SHORT: Record<StationId, string> = { saw: "Saw", welder: "Weld", paint: "Paint", bench: "Bench" };

export const STATION_COLOR: Record<StationId, string> = {
  saw: "#2f6fde",
  welder: "#e2530a",
  paint: "#0d8ea0",
  bench: "#8b4fd6"
};

/** A second machine wears its station's colour and its short name with a 2. */
export const colorOf = (place: string) => STATION_COLOR[baseOf(place)];

/** One colour for each job, so a job reads the same in every lane of the schedule. */
export const JOB_COLORS = ["#2f6fde", "#e2530a", "#17734a", "#8b4fd6", "#b98300", "#0d8ea0", "#c2337a", "#5b6470"];
