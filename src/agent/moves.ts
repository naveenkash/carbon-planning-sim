// SPDX-License-Identifier: AGPL-3.0-only
// The moves the agent may make, read from what the model wrote. Nothing the model writes is trusted:
// a move is rebuilt field by field, and the game itself still refuses one that breaks a rule.
import { DEADLINE_TYPES, MAX_PRIORITY } from "../game/game.ts";
import type { Move } from "../game/types.ts";
import { CREW, type PersonId, type Place, STATIONS, type StationId } from "../game/world.ts";

/** What the model is told a move looks like. The game's own checks are the real rule. */
export const MOVE_SCHEMA = {
  type: "object",
  description: [
    "One change to the week. Exactly one of these shapes:",
    '{"type":"release","plannedOrderId":"<ticket id>"} starts a make ticket as a job or places a buy ticket as a purchase order.',
    '{"type":"decline","orderId":"<order id>"} turns down an order that arrived this week.',
    '{"type":"assign","personId":"<person>","day":"week" or 0-4 (0 is Monday),"stationId":"<station or second machine>" or null} puts a person at a station; null is a day off the floor.',
    '{"type":"overtime","stationId":"<station>","shift":"saturday" or "evening" or null} opens a station on Saturday or until 22:00 on weekdays this week; null takes the shift away.',
    '{"type":"machine","stationId":"<station>" or null} rents a second machine for a station this week; null sends it back.',
    '{"type":"train","personId":"<person>","stationId":"<station>"} pays to train a person on one more station, usable from next week.',
    '{"type":"rush","jobId":"<job id>"} pays to make a job on the floor ASAP, ahead of every other job.',
    '{"type":"deadline","jobId":"<job id>","deadlineType":"ASAP" | "Hard Deadline" | "Soft Deadline" | "No Deadline"} sets how firm a job\'s due date is.',
    '{"type":"priority","jobId":"<job id>","priority":1-5} orders jobs that are otherwise level; 1 goes first.',
    '{"type":"expedite","poId":"<purchase order id>"} pays the supplier to bring an open purchase order a week sooner.'
  ].join("\n"),
  properties: {
    type: {
      type: "string",
      enum: ["release", "decline", "assign", "overtime", "machine", "train", "rush", "deadline", "priority", "expedite"]
    },
    plannedOrderId: { type: "string" },
    orderId: { type: "string" },
    personId: { type: "string" },
    day: { description: '"week" or a weekday number 0 to 4' },
    stationId: { type: ["string", "null"] },
    shift: { type: ["string", "null"] },
    jobId: { type: "string" },
    deadlineType: { type: "string" },
    priority: { type: "integer" },
    poId: { type: "string" }
  },
  required: ["type"]
} as const;

const text = (value: unknown): value is string => typeof value === "string" && value.length > 0 && value.length < 80;
const person = (value: unknown): value is PersonId => CREW.some((member) => member.id === value);
const station = (value: unknown): value is StationId => STATIONS.some((id) => id === value);

/** The move the model meant, or a sentence saying what is wrong with what it wrote. */
export function readMove(raw: unknown): Move | string {
  if (typeof raw !== "object" || raw === null) return "A move must be an object.";
  const move = raw as Record<string, unknown>;
  switch (move.type) {
    case "release":
      return text(move.plannedOrderId)
        ? { type: "release", plannedOrderId: move.plannedOrderId }
        : "release needs plannedOrderId.";
    case "decline":
      return text(move.orderId) ? { type: "decline", orderId: move.orderId } : "decline needs orderId.";
    case "rush":
      return text(move.jobId) ? { type: "rush", jobId: move.jobId } : "rush needs jobId.";
    case "expedite":
      return text(move.poId) ? { type: "expedite", poId: move.poId } : "expedite needs poId.";
    case "deadline": {
      const deadlineType = DEADLINE_TYPES.find((type) => type === move.deadlineType);
      return text(move.jobId) && deadlineType
        ? { type: "deadline", jobId: move.jobId, deadlineType }
        : `deadline needs jobId and deadlineType, one of ${DEADLINE_TYPES.join(", ")}.`;
    }
    case "priority":
      return text(move.jobId) &&
        typeof move.priority === "number" &&
        Number.isInteger(move.priority) &&
        move.priority >= 1 &&
        move.priority <= MAX_PRIORITY
        ? { type: "priority", jobId: move.jobId, priority: move.priority }
        : `priority needs jobId and a priority from 1 to ${MAX_PRIORITY}.`;
    case "overtime":
      return station(move.stationId) && (move.shift === "saturday" || move.shift === "evening" || move.shift === null)
        ? { type: "overtime", stationId: move.stationId, shift: move.shift }
        : 'overtime needs a stationId and a shift of "saturday", "evening" or null.';
    case "machine":
      return station(move.stationId) || move.stationId === null
        ? { type: "machine", stationId: move.stationId }
        : "machine needs a stationId, or null to send the machine back.";
    case "train":
      return person(move.personId) && station(move.stationId)
        ? { type: "train", personId: move.personId, stationId: move.stationId }
        : "train needs a personId and a stationId.";
    case "assign": {
      const day = move.day;
      const dayOk = day === "week" || (typeof day === "number" && Number.isInteger(day) && day >= 0 && day <= 4);
      return person(move.personId) && dayOk && (text(move.stationId) || move.stationId === null)
        ? { type: "assign", personId: move.personId, day, stationId: move.stationId as Place | null }
        : 'assign needs a personId, a day ("week" or 0 to 4) and a stationId or null.';
    }
    default:
      return `There is no move of type ${JSON.stringify(move.type)}.`;
  }
}

/** A list of moves as the model wrote it: the ones that read, and what was wrong with the rest. */
export function readMoves(raw: unknown): { moves: Move[]; faults: string[] } {
  if (!Array.isArray(raw)) return { moves: [], faults: ["moves must be a list."] };
  if (raw.length > 60) return { moves: [], faults: ["A week takes at most 60 moves."] };
  const moves: Move[] = [];
  const faults: string[] = [];
  raw.forEach((entry, index) => {
    const move = readMove(entry);
    if (typeof move === "string") faults.push(`Move ${index + 1}: ${move}`);
    else moves.push(move);
  });
  return { moves, faults };
}
