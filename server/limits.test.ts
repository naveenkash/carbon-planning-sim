// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { addressKey, createGate, fromAnotherSite, type Limits, setting, visitorOf } from "./limits.ts";

const LIMITS: Limits = { visitorAnHour: 2, visitorADay: 3, everyoneADay: 5, visitorAtOnce: 1, everyoneAtOnce: 2 };
const HOUR = 3_600_000;
const NOON = Date.parse("2026-03-02T12:00:00Z");

/** Asks and, when let in, finishes at once, so only the counts are in play. */
const ask = (gate: ReturnType<typeof createGate>, visitor: string, at: number) => {
  const pass = gate.enter(visitor, at);
  if (pass.ok) pass.leave();
  return pass.ok ? "in" : pass.why;
};

describe("the gate", () => {
  it("turns one visitor away at the hour's limit and lets them back an hour after their first plan", () => {
    const gate = createGate(LIMITS);
    expect(ask(gate, "a", NOON)).toBe("in");
    expect(ask(gate, "a", NOON + 1000)).toBe("in");
    const third = gate.enter("a", NOON + 2000);
    expect(third).toMatchObject({ ok: false, why: "visitor-hour", retryAfterSeconds: 3598 });
    expect(ask(gate, "b", NOON + 2000)).toBe("in");
    expect(ask(gate, "a", NOON + HOUR - 1)).toBe("visitor-hour");
    expect(ask(gate, "a", NOON + HOUR)).toBe("in");
  });

  it("holds one visitor to the day's limit however they space their plans", () => {
    const gate = createGate(LIMITS);
    for (const hours of [0, 2, 4]) expect(ask(gate, "a", NOON + hours * HOUR)).toBe("in");
    expect(ask(gate, "a", NOON + 6 * HOUR)).toBe("visitor-day");
    // The day is the 24 hours behind them, not the calendar day: midnight frees nothing.
    expect(ask(gate, "a", NOON + 13 * HOUR)).toBe("visitor-day");
    expect(ask(gate, "a", NOON + 24 * HOUR)).toBe("in");
  });

  it("stops everyone at the day's total, whatever address they come from, until the next day", () => {
    const gate = createGate(LIMITS);
    for (let n = 0; n < 5; n++) expect(ask(gate, `visitor-${n}`, NOON + n)).toBe("in");
    expect(ask(gate, "somebody new", NOON + 10)).toBe("everyone-day");
    expect(ask(gate, "somebody new", Date.parse("2026-03-03T00:00:00Z"))).toBe("in");
  });

  it("does not count a plan that was turned away", () => {
    const gate = createGate({ ...LIMITS, everyoneADay: 3 });
    expect(ask(gate, "a", NOON)).toBe("in");
    expect(ask(gate, "a", NOON)).toBe("in");
    for (let n = 0; n < 20; n++) expect(ask(gate, "a", NOON)).toBe("visitor-hour");
    expect(ask(gate, "b", NOON)).toBe("in");
  });

  it("lets a visitor plan one week at a time, and frees the place only once", () => {
    const gate = createGate({ ...LIMITS, visitorAnHour: 9, visitorADay: 9, everyoneADay: 9 });
    const first = gate.enter("a", NOON);
    expect(first.ok).toBe(true);
    expect(ask(gate, "a", NOON)).toBe("visitor-busy");
    const other = gate.enter("b", NOON);
    expect(other.ok).toBe(true);
    expect(ask(gate, "c", NOON)).toBe("everyone-busy");
    if (first.ok) {
      first.leave();
      first.leave();
    }
    // Leaving twice freed one place, not b's as well.
    expect(gate.enter("c", NOON).ok).toBe(true);
    expect(ask(gate, "d", NOON)).toBe("everyone-busy");
  });
});

describe("who is asking", () => {
  it("never believes a forwarded address off Vercel", () => {
    const headers = new Headers({ "x-forwarded-for": "9.9.9.9", "x-vercel-forwarded-for": "8.8.8.8" });
    expect(visitorOf(headers, "203.0.113.7", false)).toBe("203.0.113.7");
    expect(visitorOf(headers, undefined, false)).toBe("unknown");
  });

  it("takes Vercel's own header first, and the first address in it", () => {
    const headers = new Headers({ "x-forwarded-for": "9.9.9.9", "x-vercel-forwarded-for": "8.8.8.8, 10.0.0.1" });
    expect(visitorOf(headers, undefined, true)).toBe("8.8.8.8");
  });

  it("counts every address of one IPv6 block as the same visitor", () => {
    expect(addressKey("2001:db8:12:34:aaaa:bbbb:cccc:dddd")).toBe("2001:db8:12:34::/64");
    expect(addressKey("2001:0db8:0012:0034::1")).toBe("2001:db8:12:34::/64");
    expect(addressKey("2001:db8:12:35::1")).not.toBe(addressKey("2001:db8:12:34::1"));
    expect(addressKey("2001:db8::1")).toBe("2001:db8:0:0::/64");
    expect(addressKey("::1")).toBe("0:0:0:0::/64");
    expect(addressKey("::ffff:192.0.2.4")).toBe("192.0.2.4");
    expect(addressKey("[fe80::1%en0]")).toBe("fe80:0:0:0::/64");
  });
});

describe("where a request came from", () => {
  const post = (headers: Record<string, string>) =>
    new Request("https://game.example/api/plan", { method: "POST", headers });

  it("refuses a browser on another site, and a page opened from nowhere", () => {
    expect(fromAnotherSite(post({ "sec-fetch-site": "cross-site" }))).toBe(true);
    expect(fromAnotherSite(post({ "sec-fetch-site": "same-site" }))).toBe(true);
    expect(fromAnotherSite(post({ "sec-fetch-site": "none" }))).toBe(true);
    expect(fromAnotherSite(post({ "sec-fetch-site": "same-origin" }))).toBe(false);
  });

  it("falls back to the origin for a browser that does not say", () => {
    expect(fromAnotherSite(post({ origin: "https://elsewhere.example" }))).toBe(true);
    expect(fromAnotherSite(post({ origin: "https://game.example.elsewhere.example" }))).toBe(true);
    expect(fromAnotherSite(post({ origin: "null" }))).toBe(true);
    expect(fromAnotherSite(post({ origin: "https://game.example" }))).toBe(false);
    expect(fromAnotherSite(post({}))).toBe(false);
  });
});

describe("a limit from the settings", () => {
  it("takes 0 as nobody, and nonsense as the default", () => {
    expect(setting("0", 8)).toBe(0);
    expect(setting("12", 8)).toBe(12);
    expect(setting(undefined, 8)).toBe(8);
    expect(setting("", 8)).toBe(8);
    expect(setting("-3", 8)).toBe(8);
    expect(setting("lots", 8)).toBe(8);
  });
});
