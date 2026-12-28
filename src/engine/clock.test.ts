// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { describe, expect, it } from "vitest";
import { plantDays, plantTime } from "./clock.ts";

const HOUR = 3_600_000;
const utc = (iso: string) => Date.parse(iso);

describe("plantTime", () => {
  it("reads the day and time on the plant's clock, not UTC's", () => {
    expect(plantTime(utc("2027-01-04T22:30:00Z"), "Asia/Kolkata")).toEqual({
      day: "2027-01-05",
      time: "04:00"
    });
  });

  it("puts the last minute before midnight on the day that is ending", () => {
    expect(plantTime(utc("2027-01-04T23:59:00Z"), "UTC")).toEqual({
      day: "2027-01-04",
      time: "23:59"
    });
  });
});

describe("plantDays", () => {
  it("returns no day for an empty or backward range", () => {
    const at = utc("2027-01-04T00:00:00Z");
    expect(plantDays(at, at, "UTC")).toEqual([]);
    expect(plantDays(at, at - HOUR, "UTC")).toEqual([]);
  });

  it("leaves out the day that starts where the range ends", () => {
    const days = plantDays(
      utc("2027-01-04T00:00:00Z"),
      utc("2027-01-06T00:00:00Z"),
      "UTC"
    );
    expect(days.map((day) => day.dateKey)).toEqual([
      "2027-01-04",
      "2027-01-05"
    ]);
  });

  it("includes the whole day a range starts or ends inside", () => {
    const days = plantDays(
      utc("2027-01-04T15:00:00Z"),
      utc("2027-01-05T00:00:01Z"),
      "UTC"
    );
    expect(days.map((day) => day.dateKey)).toEqual([
      "2027-01-04",
      "2027-01-05"
    ]);
    expect(days[0]?.start).toBe(utc("2027-01-04T00:00:00Z"));
  });

  it("gives the day the clocks go forward 23 hours and loses no day", () => {
    const days = plantDays(
      utc("2027-03-13T12:00:00Z"),
      utc("2027-03-16T12:00:00Z"),
      "America/New_York"
    );
    expect(days.map((day) => day.dateKey)).toEqual([
      "2027-03-13",
      "2027-03-14",
      "2027-03-15",
      "2027-03-16"
    ]);
    expect(((days[1]?.end ?? 0) - (days[1]?.start ?? 0)) / HOUR).toBe(23);
  });

  it("stops at a bounded number of days for a range with no end", () => {
    expect(
      plantDays(utc("2027-01-04T00:00:00Z"), Infinity, "UTC").length
    ).toBeLessThanOrEqual(400);
  });
});
