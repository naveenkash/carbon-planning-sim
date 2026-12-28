// SPDX-License-Identifier: AGPL-3.0-only
// Customers as people: a drawn face, how much they trust the shop, and a call from them.
// Everything here only shows what src/game/customers.ts works out.
import { type CSSProperties, useEffect, useRef, useState } from "react";
import { type CustomerCard, MOOD_MAX } from "../../game/customers.ts";
import "./customers.css";

/** A small, stable number from a name, so a customer looks the same every time. */
function hash(text: string): number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

const SKIN = ["#f3d2b3", "#e6b990", "#c99468", "#a06e48", "#7a4f33"] as const;
const HAIR = ["#2b2320", "#5a3a22", "#8a5a2b", "#b9b3a8", "#1d1f26", "#a8431f"] as const;
/** Hair drawn over a head centred at 20,21 with radius 11. Each is one closed shape. */
const HAIR_SHAPES = [
  // Short crop
  "M9.4 18.5C9.6 11.8 14 8.6 20 8.6s10.4 3.2 10.6 9.9c-2.6-3.4-6-4.6-10.6-4.6s-8 1.2-10.6 4.6z",
  // Side parting, swept to the right
  "M9.2 20C8.6 12.4 13.4 8.2 20.4 8.4c6 .2 10.6 4 10.4 11.4-1.6-3.6-4.4-5.6-8-6.2-4.6 2.6-9.2 3.6-13.6 6.4z",
  // Bob that comes down beside the cheeks
  "M8.6 26.5C7.4 15 12.4 8.2 20 8.2S32.6 15 31.4 26.5c-1.4-.2-2.2-1-2.4-2.4.4-5-1-8.2-3-10.2-3.6 1.6-8.4 1.8-12 0-2 2-3.4 5.2-3 10.2-.2 1.4-1 2.2-2.4 2.4z",
  // Curls
  "M9 19.2c-2.2-1.2-2-4.6.4-5.2-.2-2.8 2.6-4.6 4.8-3.4 1-2.4 4.4-2.8 5.8-.8 1.4-2 4.8-1.6 5.8.8 2.2-1.2 5 .6 4.8 3.4 2.4.6 2.6 4 .4 5.2-1.6-3.4-5.4-5.4-11-5.4s-9.4 2-11 5.4z",
  // Top knot
  "M17.4 8.4a2.9 2.9 0 115.2 0c4.6.8 7.8 4.2 8 10.1-2.6-3.4-6-4.6-10.6-4.6s-8 1.2-10.6 4.6c.2-5.9 3.4-9.3 8-10.1z",
  // Nearly bald: a thin band above the ears
  "M9.2 19.5c.2-2.4.8-4.3 1.9-5.9.4 1.5.5 3 .1 4.6zm21.6 0c-.2-2.4-.8-4.3-1.9-5.9-.4 1.5-.5 3-.1 4.6z"
] as const;

/** 0 cross, 1 neutral, 2 pleased. */
const feeling = (mood: number) => (mood <= 1 ? 0 : mood <= 3 ? 1 : 2);
/** The mouth is always one curve, so it can ease from one feeling to the next. */
const MOUTH = ["M15.6 27.2Q20 23.9 24.4 27.2", "M16 26.2Q20 26.6 24 26.2", "M15.2 25.2Q20 30.2 24.8 25.2"] as const;
/** How far each brow tips, in degrees: down toward the nose when cross, lifted when pleased. */
const BROW = [16, 0, -9] as const;

/**
 * A drawn face for a customer. Hair, skin and glasses come from the name, so each one is
 * recognisable; the mouth and brows follow how much they trust the shop.
 */
export function CustomerFace({ card, mood, size = 28 }: { card: CustomerCard; mood: number; size?: number }) {
  const seed = hash(card.name);
  const skin = SKIN[seed % SKIN.length]!;
  const hair = HAIR[(seed >>> 4) % HAIR.length]!;
  const shape = HAIR_SHAPES[(seed >>> 9) % HAIR_SHAPES.length]!;
  const glasses = (seed >>> 14) % 3 === 0;
  const freckles = (seed >>> 17) % 4 === 0;
  const felt = feeling(mood);
  const ink = "#2a221d";
  return (
    <svg className="cust-face" width={size} height={size} viewBox="0 0 40 40" aria-hidden="true" focusable="false">
      <circle cx="20" cy="20" r="19" fill={`hsl(${card.hue} 46% 86%)`} />
      <circle cx="20" cy="20" r="18.4" fill="none" stroke={`hsl(${card.hue} 38% 62%)`} strokeWidth="1.2" />
      {/* Shoulders in the customer's colour, cut off by the round frame. */}
      <path
        d="M7.5 37.5C8.5 31.6 13 29.8 20 29.8s11.5 1.8 12.5 7.7A19 19 0 0120 39a19 19 0 01-12.5-1.5z"
        fill={`hsl(${card.hue} 44% 46%)`}
      />
      <ellipse cx="9.3" cy="21.8" rx="1.7" ry="2.3" fill={skin} />
      <ellipse cx="30.7" cy="21.8" rx="1.7" ry="2.3" fill={skin} />
      <circle cx="20" cy="21" r="11" fill={skin} />
      <path d={shape} fill={hair} />
      <g className="cust-brow" style={{ rotate: `${BROW[felt]}deg`, transformOrigin: "16px 17.6px" } as CSSProperties}>
        <path d="M13.6 17.6h4.8" stroke={ink} strokeWidth="1.3" strokeLinecap="round" />
      </g>
      <g className="cust-brow" style={{ rotate: `${-BROW[felt]}deg`, transformOrigin: "24px 17.6px" } as CSSProperties}>
        <path d="M21.6 17.6h4.8" stroke={ink} strokeWidth="1.3" strokeLinecap="round" />
      </g>
      <circle cx="16" cy="21" r="1.25" fill={ink} />
      <circle cx="24" cy="21" r="1.25" fill={ink} />
      {glasses && (
        <g fill="none" stroke={ink} strokeWidth="0.9" opacity="0.85">
          <circle cx="16" cy="21" r="3.1" />
          <circle cx="24" cy="21" r="3.1" />
          <path d="M19.1 21h1.8M12.9 20.6l-2.6-.8M27.1 20.6l2.6-.8" strokeLinecap="round" />
        </g>
      )}
      {freckles && (
        <g fill={ink} opacity="0.28">
          <circle cx="13.4" cy="24.2" r="0.45" />
          <circle cx="14.9" cy="24.9" r="0.45" />
          <circle cx="25.1" cy="24.9" r="0.45" />
          <circle cx="26.6" cy="24.2" r="0.45" />
        </g>
      )}
      <circle
        className="cust-blush"
        cx="13.6"
        cy="24.6"
        r="1.9"
        fill="#e2530a"
        style={{ opacity: felt === 2 ? 0.22 : 0 }}
      />
      <circle
        className="cust-blush"
        cx="26.4"
        cy="24.6"
        r="1.9"
        fill="#e2530a"
        style={{ opacity: felt === 2 ? 0.22 : 0 }}
      />
      <path
        className="cust-mouth"
        d={MOUTH[felt]}
        style={{ d: `path("${MOUTH[felt]}")` } as CSSProperties}
        fill="none"
        stroke={ink}
        strokeWidth="1.4"
        strokeLinecap="round"
      />
    </svg>
  );
}

/** Five small dots, as many filled as the customer trusts the shop. */
export function Mood({ card, mood }: { card: CustomerCard; mood: number }) {
  const filled = Math.max(0, Math.min(MOOD_MAX, Math.round(mood)));
  return (
    <span
      className="cust-mood"
      role="img"
      aria-label={`${card.name} trusts you ${filled} of ${MOOD_MAX}`}
      data-tip={`${card.name} trusts you ${filled} of ${MOOD_MAX}. ${card.about}`}
    >
      {Array.from({ length: MOOD_MAX }, (_, index) => (
        <i key={index} className={index < filled ? "on" : ""} />
      ))}
    </span>
  );
}

/** How long a call stays before it eases away, and how long the easing takes. */
const CALL_MS = 6000;
const LEAVE_MS = 450;

/**
 * A phone call from a customer, docked at the top of the Orders panel: their face, their name
 * and one line they say. It eases away by itself, or at a click.
 */
export function CustomerCall({
  card,
  mood,
  line,
  tone,
  onDone
}: {
  card: CustomerCard;
  mood: number;
  line: string;
  tone: "good" | "bad" | "plain";
  onDone: () => void;
}) {
  const [leaving, setLeaving] = useState(false);
  const done = useRef(onDone);
  done.current = onDone;
  useEffect(() => {
    const timer = setTimeout(() => setLeaving(true), CALL_MS);
    return () => clearTimeout(timer);
  }, []);
  useEffect(() => {
    if (!leaving) return;
    const timer = setTimeout(() => done.current(), LEAVE_MS);
    return () => clearTimeout(timer);
  }, [leaving]);
  return (
    <button
      type="button"
      className={`cust-call ${tone} ${leaving ? "leaving" : ""}`}
      aria-live="polite"
      onClick={() => setLeaving(true)}
    >
      <span className="cust-call-in">
        <span className="cust-ring">
          <CustomerFace card={card} mood={mood} size={44} />
        </span>
        <span className="cust-said">
          <b>{card.name}</b>
          <q>{line}</q>
        </span>
      </span>
    </button>
  );
}
