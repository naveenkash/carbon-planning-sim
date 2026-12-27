// SPDX-License-Identifier: AGPL-3.0-only

/**
 * A seeded random stream (mulberry32). The state is one number, so a run can
 * be saved, resumed and replayed from its seed.
 */
export type Rng = { state: number };

export function rng(seed: number): Rng {
  // Any number is a valid seed: fold it into 32 unsigned bits.
  return { state: (Number.isFinite(seed) ? Math.trunc(seed) : 0) >>> 0 };
}

/** The next number in [0, 1), and the stream after it. */
export function next(r: Rng): [number, Rng] {
  const state = (r.state + 0x6d2b79f5) >>> 0;
  let t = state;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return [((t ^ (t >>> 14)) >>> 0) / 4294967296, { state }];
}

/** A whole number from `min` to `max`, both included. */
export function nextInt(r: Rng, min: number, max: number): [number, Rng] {
  const [value, after] = next(r);
  return [min + Math.floor(value * (max - min + 1)), after];
}

/** One entry of a non-empty list. */
export function pick<T>(r: Rng, list: readonly T[]): [T, Rng] {
  const [index, after] = nextInt(r, 0, list.length - 1);
  return [list[index] as T, after];
}
