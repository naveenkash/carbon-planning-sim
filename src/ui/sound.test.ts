// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { bedTargets, clamp01, MUTED_KEY, rateLimiter, readMuted, sound, writeMuted } from "./sound.ts";

const store = (start: Record<string, string> = {}) => {
  const kept = { ...start };
  return {
    kept,
    getItem: (key: string) => kept[key] ?? null,
    setItem: (key: string, value: string) => {
      kept[key] = value;
    }
  };
};
const broken = {
  getItem: () => {
    throw new Error("blocked");
  },
  setItem: () => {
    throw new Error("full");
  }
};
const day = { saw: 1, welder: 1, paint: 1, bench: 1, busy: 1, night: 0 };

describe("clamp01", () => {
  it("holds a level between 0 and 1", () => {
    expect(clamp01(0.4)).toBe(0.4);
    expect(clamp01(-2)).toBe(0);
    expect(clamp01(7)).toBe(1);
  });

  it("treats what is not a number as silence, never as full volume", () => {
    expect(clamp01(Number.NaN)).toBe(0);
    expect(clamp01(Number.POSITIVE_INFINITY)).toBe(0);
    expect(clamp01(undefined as unknown as number)).toBe(0);
  });
});

describe("rateLimiter", () => {
  it("lets the first through, and the next only once the gap has passed", () => {
    const may = rateLimiter(10);
    expect(may(5)).toBe(true);
    expect(may(5.05)).toBe(false);
    expect(may(5.099)).toBe(false);
    expect(may(5.11)).toBe(true);
    expect(may(5.2)).toBe(false);
  });

  it("lets through about twelve of a hundred asked for in one second", () => {
    const may = rateLimiter(12);
    const through = Array.from({ length: 100 }, (_, i) => may(i / 100)).filter(Boolean).length;
    expect(through).toBeGreaterThanOrEqual(11);
    expect(through).toBeLessThanOrEqual(12);
  });

  it("starts again when the clock goes back, so a new audio clock is not locked out", () => {
    const may = rateLimiter(12);
    expect(may(900)).toBe(true);
    expect(may(0.01)).toBe(true);
    expect(may(0.02)).toBe(false);
  });
});

describe("the mute choice", () => {
  it("is not muted until the player says so", () => {
    expect(readMuted(store())).toBe(false);
    expect(readMuted(null)).toBe(false);
  });

  it("is kept, and read back, both ways", () => {
    const kept = store();
    writeMuted(kept, true);
    expect(kept.kept[MUTED_KEY]).toBe("1");
    expect(readMuted(kept)).toBe(true);
    writeMuted(kept, false);
    expect(readMuted(kept)).toBe(false);
  });

  it("reads anything else in the store as not muted", () => {
    expect(readMuted(store({ [MUTED_KEY]: "true" }))).toBe(false);
    expect(readMuted(store({ [MUTED_KEY]: "" }))).toBe(false);
  });

  it("survives a store that is blocked or full", () => {
    expect(readMuted(broken)).toBe(false);
    expect(() => writeMuted(broken, true)).not.toThrow();
    expect(() => writeMuted(null, true)).not.toThrow();
  });
});

describe("bedTargets", () => {
  it("is silent for a silent floor", () => {
    const { gain } = bedTargets({ saw: 0, welder: 0, paint: 0, bench: 0, busy: 0, night: 0 });
    expect(Object.values(gain).every((level) => level === 0)).toBe(true);
  });

  it("keeps every bed well under the cues, even with everything running", () => {
    const { gain } = bedTargets(day);
    for (const level of Object.values(gain)) {
      expect(level).toBeGreaterThan(0);
      expect(level).toBeLessThanOrEqual(0.25);
    }
  });

  it("follows each station's own level and no other's", () => {
    const { gain } = bedTargets({ ...day, saw: 0.5, welder: 0 });
    expect(gain.saw).toBeCloseTo(bedTargets(day).gain.saw / 2);
    expect(gain.welder).toBe(0);
    expect(gain.paint).toBe(bedTargets(day).gain.paint);
  });

  it("makes the night quieter but not silent, and takes the top off the hum", () => {
    const night = bedTargets({ ...day, night: 1 });
    const noon = bedTargets(day);
    for (const bed of ["saw", "welder", "paint", "bench", "busy"] as const) {
      expect(night.gain[bed]).toBeLessThan(noon.gain[bed]);
      expect(night.gain[bed]).toBeGreaterThan(0);
    }
    expect(night.humCutoff).toBeLessThan(noon.humCutoff);
    const dusk = bedTargets({ ...day, night: 0.5 });
    expect(dusk.gain.busy).toBeLessThan(noon.gain.busy);
    expect(dusk.gain.busy).toBeGreaterThan(night.gain.busy);
  });

  it("never turns a bad level into noise: out-of-range and missing numbers are held", () => {
    const { gain, humCutoff } = bedTargets({ saw: 9, welder: -3, paint: Number.NaN, bench: 1, busy: 1, night: 5 });
    expect(gain.saw).toBe(bedTargets({ ...day, night: 1 }).gain.saw);
    expect(gain.welder).toBe(0);
    expect(gain.paint).toBe(0);
    expect(humCutoff).toBe(bedTargets({ ...day, night: 1 }).humCutoff);
  });
});

describe("sound, where there is no Web Audio", () => {
  it("does nothing, and never throws", () => {
    expect(() => {
      sound.unlock();
      sound.unlock();
      sound.play("coin");
      sound.play("ship");
      sound.setFloor(day);
      sound.hush();
    }).not.toThrow();
  });

  it("still holds the mute choice for this visit", () => {
    expect(sound.muted).toBe(false);
    sound.setMuted(true);
    expect(sound.muted).toBe(true);
    sound.setMuted(false);
    expect(sound.muted).toBe(false);
  });
});
