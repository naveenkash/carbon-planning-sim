// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { count, daysAway, duration, plural } from "./words.ts";
import { startingScenario } from "./world.ts";

describe("how amounts are written", () => {
  it("names one of a thing in the singular and any other number in the plural, none included", () => {
    expect(count(1, "City Bike")).toBe("1 City Bike");
    expect(count(5, "City Bike")).toBe("5 City Bikes");
    expect(count(0, "Wheel")).toBe("0 Wheels");
  });

  it("knows the names that do not take a plain s", () => {
    expect(plural("Cargo Box", 3)).toBe("Cargo Boxes");
    expect(plural("Sheet Metal", 6)).toBe("Sheet Metal");
  });

  it("gives every item in the shop a plural that is not just the name with a doubled ending", () => {
    for (const item of startingScenario().items) {
      const many = plural(item.name, 2);
      expect(many, item.name).not.toMatch(/ss$|xs$/);
      expect(many.startsWith(item.name.slice(0, -1))).toBe(true);
    }
  });

  it("writes time as hours and minutes, and leaves out the part that is zero", () => {
    expect(duration(9.25)).toBe("9 hr 15 min");
    expect(duration(40)).toBe("40 hr");
    expect(duration(0.75)).toBe("45 min");
    expect(duration(0)).toBe("0 min");
    // 59.6 minutes is an hour, not "0 hr 60 min"
    expect(duration(0.9934)).toBe("1 hr");
    expect(duration(1.999)).toBe("2 hr");
  });

  it("says how much time is left until a due day, and how late after it", () => {
    expect([0, 1, 2, 18, -1, -3].map(daysAway)).toEqual([
      "due today",
      "1 day left",
      "2 days left",
      "18 days left",
      "1 day late",
      "3 days late"
    ]);
  });
});
