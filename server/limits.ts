// SPDX-License-Identifier: AGPL-3.0-only
// Who may ask the agent for a plan, and how often. Every plan costs money, so this is what stands between a
// stranger with a script and the bill. It keeps no clock of its own: the caller says what time it is.

export type Limits = {
  /** Plans one visitor may ask for in an hour, and in a day. */
  visitorAnHour: number;
  visitorADay: number;
  /** Plans all visitors together may ask for in a day. */
  everyoneADay: number;
  /** Plans being made at the same moment: for one visitor, and for everyone. */
  visitorAtOnce: number;
  everyoneAtOnce: number;
};

/** Why somebody was turned away. */
export type Refusal = "visitor-hour" | "visitor-day" | "everyone-day" | "visitor-busy" | "everyone-busy";

export type Pass = { ok: true; leave: () => void } | { ok: false; why: Refusal; retryAfterSeconds: number };

const HOUR = 3_600_000;
const DAY = 24 * HOUR;

/**
 * The gate one running copy of the server keeps. It counts in memory, so a host that runs several copies, or
 * starts a fresh one, counts again from nothing: the host's own rate limit and a spending limit on the API key
 * are what hold then.
 */
export function createGate(limits: Limits) {
  const asked = new Map<string, number[]>();
  const planning = new Map<string, number>();
  let inAll = 0;
  let today = { day: "", count: 0 };

  return {
    enter(visitor: string, now: number): Pass {
      const day = new Date(now).toISOString().slice(0, 10);
      if (today.day !== day) today = { day, count: 0 };
      const lately = (asked.get(visitor) ?? []).filter((at) => now - at < DAY);
      if (lately.length > 0) asked.set(visitor, lately);
      else asked.delete(visitor);
      const thisHour = lately.filter((at) => now - at < HOUR);
      const no = (why: Refusal, retryAfterSeconds: number): Pass => ({ ok: false, why, retryAfterSeconds });

      if ((planning.get(visitor) ?? 0) >= limits.visitorAtOnce) return no("visitor-busy", 60);
      if (thisHour.length >= limits.visitorAnHour)
        return no("visitor-hour", Math.ceil(((thisHour[0] ?? now) + HOUR - now) / 1000));
      if (lately.length >= limits.visitorADay)
        return no("visitor-day", Math.ceil(((lately[0] ?? now) + DAY - now) / 1000));
      if (today.count >= limits.everyoneADay)
        return no("everyone-day", Math.ceil((Date.parse(`${day}T00:00:00Z`) + DAY - now) / 1000));
      if (inAll >= limits.everyoneAtOnce) return no("everyone-busy", 60);

      asked.set(visitor, [...lately, now]);
      today.count++;
      planning.set(visitor, (planning.get(visitor) ?? 0) + 1);
      inAll++;
      // Many addresses that each asked once must not grow this without end.
      if (asked.size > 5000)
        for (const [key, times] of asked) if (times.every((at) => now - at >= DAY)) asked.delete(key);

      let left = false;
      return {
        ok: true,
        leave() {
          // Leaving twice must not free a place somebody else holds.
          if (left) return;
          left = true;
          inAll--;
          const mine = (planning.get(visitor) ?? 1) - 1;
          if (mine > 0) planning.set(visitor, mine);
          else planning.delete(visitor);
        }
      };
    }
  };
}

/** A limit from the server's settings. 0 is a real answer (nobody may); nonsense falls back to the default. */
export function setting(value: string | undefined, fallback: number): number {
  if (value === undefined || value.trim() === "") return fallback;
  const read = Number(value);
  return Number.isFinite(read) && read >= 0 ? Math.floor(read) : fallback;
}

/**
 * The address limits are counted against. One home or phone has a whole block of IPv6 addresses (a /64) and can
 * change within it at will, so all of a block counts as one visitor.
 */
export function addressKey(address: string): string {
  const text = address
    .trim()
    .toLowerCase()
    .replace(/^\[|\]$/g, "")
    .replace(/%.*$/, "");
  const mapped = /^::ffff:(\d+\.\d+\.\d+\.\d+)$/.exec(text);
  if (mapped?.[1]) return mapped[1];
  if (!text.includes(":")) return text.slice(0, 64);
  const [head = "", tail] = text.split("::");
  const front = head ? head.split(":") : [];
  const back = tail ? tail.split(":") : [];
  const groups =
    tail === undefined ? front : [...front, ...Array(Math.max(0, 8 - front.length - back.length)).fill("0"), ...back];
  return `${groups
    .slice(0, 4)
    .map((group) => group.replace(/^0+(?=.)/, "").slice(0, 4))
    .join(":")}::/64`;
}

/**
 * Who is asking. A header a browser can write itself is never believed: on Vercel the address is the one
 * Vercel puts on the request, and anywhere else it is the address of the connection, which the caller passes.
 * With neither, everybody is one visitor and shares one limit, which errs on the side of the bill.
 */
export function visitorOf(headers: Headers, connection: string | undefined, onVercel: boolean): string {
  if (onVercel) {
    const named = headers.get("x-vercel-forwarded-for") ?? headers.get("x-forwarded-for");
    const first = named?.split(",")[0]?.trim();
    if (first) return addressKey(first);
  }
  return connection ? addressKey(connection) : "unknown";
}

/**
 * True when a browser sent this from another site's page. Another site could otherwise have each of its own
 * visitors ask for plans, every one from a fresh address and so under every per-visitor limit.
 */
export function fromAnotherSite(request: Request): boolean {
  const site = request.headers.get("sec-fetch-site");
  if (site) return site !== "same-origin";
  const origin = request.headers.get("origin");
  if (!origin) return false;
  let host: string;
  try {
    host = new URL(origin).host;
  } catch {
    return true;
  }
  const here = [new URL(request.url).host, request.headers.get("x-forwarded-host"), request.headers.get("host")];
  return !here.includes(host);
}
