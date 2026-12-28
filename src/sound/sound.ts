// SPDX-License-Identifier: AGPL-3.0-only
/**
 * The game's sound: short cues for what the player does, and quiet beds for what the floor is doing.
 * Everything is made with the Web Audio API; there are no audio files. Where there is no Web Audio
 * (a test run, an old browser) every call does nothing.
 */

export type Cue =
  | "pick"
  | "drop"
  | "refuse"
  | "start"
  | "stop"
  | "ship"
  | "coin"
  | "fee"
  | "truck"
  | "bell"
  | "machine"
  | "page";
/** How loud each part of the floor is, 0 to 1. `night` is how far into the night it is. */
export type FloorSound = { saw: number; welder: number; paint: number; bench: number; busy: number; night: number };

/** Where the mute choice is kept between visits. */
export const MUTED_KEY = "due-date:muted";
/** The loudest the whole game gets, before the limiter. */
const MASTER = 0.25;
/** Seconds a bed takes to get most of the way to a new level. Long enough that nothing clicks. */
const BED_EASE = 0.35;
/** The most coins that may ring in a second. */
const COINS_PER_SECOND = 12;

type Bed = "saw" | "welder" | "paint" | "bench" | "busy";
/** Each bed's gain at full level. They sit well under the cues. */
const BED_FULL: Record<Bed, number> = { saw: 0.16, welder: 0.2, paint: 0.1, bench: 0.16, busy: 0.12 };
const BEDS = Object.keys(BED_FULL) as Bed[];
/** How much of the floor's sound is left at full night. */
const NIGHT_LEFT = 0.4;
/** The room hum's top frequency by day and at full night, in hertz. */
const HUM_DAY = 520;
const HUM_NIGHT = 150;

/** Holds a level between 0 and 1. Anything that is not a number is silence. */
export function clamp01(value: number): number {
  return Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0;
}

/**
 * Lets at most `perSecond` events through. Call the result with the time in seconds;
 * it answers whether this one may go.
 */
export function rateLimiter(perSecond: number): (now: number) => boolean {
  const gap = 1 / perSecond;
  let last = Number.NEGATIVE_INFINITY;
  return (now) => {
    // A clock that went backwards (a new audio context) starts the count again.
    if (now < last) last = Number.NEGATIVE_INFINITY;
    if (now - last < gap) return false;
    last = now;
    return true;
  };
}

type Store = Pick<Storage, "getItem" | "setItem">;

/** Whether the player muted the game on an earlier visit. Not muted unless they said so. */
export function readMuted(store: Store | null): boolean {
  try {
    return store?.getItem(MUTED_KEY) === "1";
  } catch {
    return false;
  }
}

/** Keeps the mute choice. A full or blocked store only costs the memory of it. */
export function writeMuted(store: Store | null, muted: boolean): void {
  try {
    store?.setItem(MUTED_KEY, muted ? "1" : "0");
  } catch {
    // The choice still holds for this visit.
  }
}

/** The gain each bed should ease to, and the hum's top frequency, for the given floor. */
export function bedTargets(levels: FloorSound): { gain: Record<Bed, number>; humCutoff: number } {
  const night = clamp01(levels.night);
  const left = 1 - (1 - NIGHT_LEFT) * night;
  const gain = {} as Record<Bed, number>;
  for (const bed of BEDS) gain[bed] = clamp01(levels[bed]) * BED_FULL[bed] * left;
  return { gain, humCutoff: HUM_DAY + (HUM_NIGHT - HUM_DAY) * night };
}

const SILENT: FloorSound = { saw: 0, welder: 0, paint: 0, bench: 0, busy: 0, night: 0 };

function storage(): Store | null {
  try {
    return typeof localStorage === "undefined" ? null : localStorage;
  } catch {
    return null;
  }
}

type Rig = {
  ctx: AudioContext;
  master: GainNode;
  noise: AudioBuffer;
  beds: {
    gain: Record<Bed, GainNode>;
    hum: BiquadFilterNode;
    /** Opened for an instant at a time to make the welder's crackle and the bench's taps. */
    crackle: GainNode;
    taps: GainNode;
    nextCrackle: number;
    nextTap: number;
  } | null;
};

let rig: Rig | null = null;
let muted = readMuted(storage());
/** What the floor last asked for, so the beds come back after the tab was hidden. Null once hushed. */
let asked: FloorSound | null = null;
let ticker: ReturnType<typeof setInterval> | null = null;
let listening = false;
const mayCoin = rateLimiter(COINS_PER_SECOND);

function contextClass(): typeof AudioContext | null {
  if (typeof window === "undefined") return null;
  const scope = window as unknown as { AudioContext?: typeof AudioContext; webkitAudioContext?: typeof AudioContext };
  return scope.AudioContext ?? scope.webkitAudioContext ?? null;
}

function build(): Rig | null {
  const Context = contextClass();
  if (!Context) return null;
  try {
    const ctx = new Context();
    // A gentle limiter after the master, so many cues at once never get harsh.
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -16;
    limiter.knee.value = 12;
    limiter.ratio.value = 6;
    limiter.attack.value = 0.004;
    limiter.release.value = 0.2;
    const master = ctx.createGain();
    master.gain.value = muted ? 0 : MASTER;
    master.connect(limiter).connect(ctx.destination);
    const noise = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const data = noise.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    return { ctx, master, noise, beds: null };
  } catch {
    return null;
  }
}

/** The running rig, or null before `unlock`, when muted, or while the browser holds the audio back. */
function live(): Rig | null {
  return rig && !muted && rig.ctx.state === "running" ? rig : null;
}

function hiss(r: Rig): AudioBufferSourceNode {
  const source = r.ctx.createBufferSource();
  source.buffer = r.noise;
  source.loop = true;
  // Each loop starts somewhere else, so two beds never play the same noise in step.
  source.start(0, Math.random() * 1.5);
  return source;
}

function filter(r: Rig, type: BiquadFilterType, frequency: number, q = 0.7): BiquadFilterNode {
  const node = r.ctx.createBiquadFilter();
  node.type = type;
  node.frequency.value = frequency;
  node.Q.value = q;
  return node;
}

function gainOf(r: Rig, value: number): GainNode {
  const node = r.ctx.createGain();
  node.gain.value = value;
  return node;
}

function hum(r: Rig, frequency: number, type: OscillatorType, level: number, into: AudioNode) {
  const osc = r.ctx.createOscillator();
  osc.type = type;
  osc.frequency.value = frequency;
  osc.connect(gainOf(r, level)).connect(into);
  osc.start();
  return osc;
}

function makeBeds(r: Rig): NonNullable<Rig["beds"]> {
  const gain = {} as Record<Bed, GainNode>;
  for (const bed of BEDS) {
    gain[bed] = gainOf(r, 0);
    gain[bed].connect(r.master);
  }

  // Saw: a band of noise for the cut, and a faint whine that wavers a little.
  hiss(r)
    .connect(filter(r, "bandpass", 1700, 0.8))
    .connect(gainOf(r, 0.55))
    .connect(gain.saw);
  const whine = hum(r, 610, "triangle", 0.05, gain.saw);
  const waver = r.ctx.createOscillator();
  waver.frequency.value = 0.7;
  waver.connect(gainOf(r, 9)).connect(whine.frequency);
  waver.start();

  // Welder: a low buzz, and crackle let through in short irregular bursts.
  hum(r, 100, "sawtooth", 0.05, filter(r, "lowpass", 320)).connect(gain.welder);
  const crackle = gainOf(r, 0);
  hiss(r)
    .connect(filter(r, "highpass", 2400))
    .connect(crackle)
    .connect(gain.welder);

  // Paint: soft air.
  hiss(r)
    .connect(filter(r, "highpass", 2800))
    .connect(filter(r, "lowpass", 7000))
    .connect(gainOf(r, 0.4))
    .connect(gain.paint);

  // Bench: light taps and now and then a ratchet.
  const taps = gainOf(r, 0);
  hiss(r)
    .connect(filter(r, "bandpass", 2600, 3))
    .connect(taps)
    .connect(gain.bench);

  // The room: a low hum that loses its top at night.
  const room = filter(r, "lowpass", HUM_DAY);
  hum(r, 55, "sine", 0.5, room);
  hum(r, 110, "sine", 0.18, room);
  hiss(r)
    .connect(filter(r, "lowpass", 420))
    .connect(gainOf(r, 0.35))
    .connect(room);
  room.connect(gain.busy);

  return { gain, hum: room, crackle, taps, nextCrackle: 0, nextTap: 0 };
}

/** Opens a gate for an instant: one grain of crackle, or one tap. */
function pulse(gate: GainNode, at: number, level: number, decay: number) {
  gate.gain.setValueAtTime(level, at);
  gate.gain.setTargetAtTime(0, at + 0.003, decay);
}

/** Writes the next stretch of crackle and taps onto the audio clock. Runs a few times a second. */
function schedule() {
  const r = rig;
  if (!r?.beds || r.ctx.state !== "running") return;
  const beds = r.beds;
  const now = r.ctx.currentTime;
  const until = now + 0.3;
  if ((asked?.welder ?? 0) > 0.01) {
    beds.nextCrackle = Math.max(beds.nextCrackle, now + 0.01);
    while (beds.nextCrackle < until) {
      pulse(beds.crackle, beds.nextCrackle, 0.35 + Math.random() * 0.65, 0.006 + Math.random() * 0.012);
      // Mostly a fast sputter, with a gap now and then as the arc breaks.
      beds.nextCrackle += Math.random() < 0.12 ? 0.12 + Math.random() * 0.25 : 0.012 + Math.random() * 0.05;
    }
  }
  if ((asked?.bench ?? 0) > 0.01) {
    beds.nextTap = Math.max(beds.nextTap, now + 0.01);
    while (beds.nextTap < until) {
      if (Math.random() < 0.25) {
        const ticks = 3 + Math.floor(Math.random() * 3);
        for (let i = 0; i < ticks; i++) pulse(beds.taps, beds.nextTap + i * 0.055, 0.45, 0.006);
        beds.nextTap += ticks * 0.055;
      } else {
        pulse(beds.taps, beds.nextTap, 0.6 + Math.random() * 0.4, 0.014);
      }
      beds.nextTap += 0.45 + Math.random() * 1.1;
    }
  }
}

function ease(levels: FloorSound) {
  const r = rig;
  if (!r?.beds) return;
  const now = r.ctx.currentTime;
  const targets = bedTargets(levels);
  for (const bed of BEDS) r.beds.gain[bed].gain.setTargetAtTime(targets.gain[bed], now, BED_EASE);
  r.beds.hum.frequency.setTargetAtTime(targets.humCutoff, now, BED_EASE);
}

function onVisibility() {
  if (typeof document === "undefined") return;
  if (document.hidden) ease(SILENT);
  else if (asked) ease(asked);
}

/** One note: a tone that starts at once and dies away, with an optional slide in pitch. */
function tone(r: Rig, type: OscillatorType, from: number, at: number, length: number, level: number, to = from) {
  const osc = r.ctx.createOscillator();
  const env = r.ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(from, at);
  if (to !== from) osc.frequency.exponentialRampToValueAtTime(Math.max(1, to), at + length);
  env.gain.setValueAtTime(0, at);
  env.gain.linearRampToValueAtTime(level, at + 0.006);
  env.gain.exponentialRampToValueAtTime(0.0001, at + length);
  osc.connect(env).connect(r.master);
  osc.start(at);
  osc.stop(at + length + 0.03);
}

/** One burst of filtered noise that dies away. */
function burst(r: Rig, type: BiquadFilterType, frequency: number, at: number, length: number, level: number, q = 0.8) {
  const source = r.ctx.createBufferSource();
  const env = r.ctx.createGain();
  source.buffer = r.noise;
  env.gain.setValueAtTime(0, at);
  env.gain.linearRampToValueAtTime(level, at + 0.004);
  env.gain.exponentialRampToValueAtTime(0.0001, at + length);
  source
    .connect(filter(r, type, frequency, q))
    .connect(env)
    .connect(r.master);
  source.start(at, Math.random() * 1.5);
  source.stop(at + length + 0.03);
}

const CUES: Record<Cue, (r: Rig, at: number) => void> = {
  // A soft pop that rises: something came up off the floor.
  pick: (r, at) => tone(r, "sine", 330, at, 0.09, 0.5, 620),
  // A soft thud: it was set down.
  drop: (r, at) => {
    tone(r, "sine", 170, at, 0.14, 0.7, 70);
    burst(r, "lowpass", 500, at, 0.06, 0.25);
  },
  // Two low notes going down: no.
  refuse: (r, at) => {
    tone(r, "triangle", 220, at, 0.13, 0.5);
    tone(r, "triangle", 165, at + 0.13, 0.2, 0.5);
  },
  // Two notes going up: the week begins.
  start: (r, at) => {
    tone(r, "triangle", 392, at, 0.14, 0.45);
    tone(r, "triangle", 587, at + 0.12, 0.28, 0.45);
  },
  // A clock stopping: one tick and a low note under it.
  stop: (r, at) => {
    burst(r, "bandpass", 3200, at, 0.03, 0.6, 4);
    tone(r, "sine", 147, at + 0.02, 0.4, 0.5);
  },
  // A warm bell: an order went out.
  ship: (r, at) => {
    tone(r, "sine", 523, at, 1.1, 0.5);
    tone(r, "sine", 784, at, 0.8, 0.22);
    tone(r, "sine", 1319, at, 0.4, 0.1);
  },
  // A bright short ting.
  coin: (r, at) => {
    tone(r, "sine", 1568, at, 0.12, 0.28);
    tone(r, "sine", 2093, at + 0.03, 0.14, 0.2);
  },
  // A dull low blip: money went out.
  fee: (r, at) => tone(r, "sine", 196, at, 0.16, 0.5, 150),
  // Three reverse beeps.
  truck: (r, at) => {
    for (let i = 0; i < 3; i++) tone(r, "square", 980, at + i * 0.42, 0.2, 0.12);
  },
  // A desk phone: two short trills.
  bell: (r, at) => {
    for (let ring = 0; ring < 2; ring++) {
      for (let i = 0; i < 7; i++) tone(r, "sine", i % 2 === 0 ? 1320 : 1100, at + ring * 0.46 + i * 0.04, 0.05, 0.22);
    }
  },
  // A heavy clunk: a machine set down.
  machine: (r, at) => {
    tone(r, "sine", 95, at, 0.4, 0.9, 42);
    burst(r, "lowpass", 380, at, 0.12, 0.6);
    burst(r, "bandpass", 1900, at + 0.01, 0.04, 0.2, 2);
  },
  // Paper: two short rustles.
  page: (r, at) => {
    burst(r, "highpass", 3200, at, 0.09, 0.3);
    burst(r, "highpass", 4200, at + 0.07, 0.12, 0.22);
  }
};

export const sound = {
  get muted(): boolean {
    return muted;
  },

  /** Turns all sound off or back on, and remembers the choice. */
  setMuted(next: boolean): void {
    muted = next;
    writeMuted(storage(), next);
    if (rig) rig.master.gain.setTargetAtTime(next ? 0 : MASTER, rig.ctx.currentTime, 0.05);
  },

  /** Browsers allow sound only after the player has done something. Call this from that first click or key. */
  unlock(): void {
    rig ??= build();
    if (!rig) return;
    if (rig.ctx.state === "suspended") void rig.ctx.resume().catch(() => undefined);
    if (!listening && typeof document !== "undefined") {
      listening = true;
      document.addEventListener("visibilitychange", onVisibility);
    }
  },

  /** Plays one short cue. */
  play(cue: Cue): void {
    const r = live();
    if (!r) return;
    const at = r.ctx.currentTime + 0.005;
    if (cue === "coin" && !mayCoin(at)) return;
    try {
      CUES[cue](r, at);
    } catch {
      // A cue that could not be made is only a missing sound.
    }
  },

  /** Says what the floor sounds like now. The beds ease there; nothing jumps. */
  setFloor(levels: FloorSound): void {
    asked = levels;
    const r = rig;
    if (!r || r.ctx.state !== "running") return;
    try {
      r.beds ??= makeBeds(r);
      ticker ??= setInterval(schedule, 120);
      if (typeof document !== "undefined" && document.hidden) return;
      ease(levels);
    } catch {
      // As for a cue.
    }
  },

  /** Lets every bed die away: the week is over. */
  hush(): void {
    asked = null;
    try {
      ease(SILENT);
    } catch {
      // Nothing was sounding.
    }
  }
};
