// SPDX-License-Identifier: AGPL-3.0-only
import {
  emptyScenario,
  type Scenario,
  type ScenarioRoutingStep,
  scenarioItem
} from "../../engine/simulator.js";

/** A run starts on this Monday. */
export const START_DAY = "2027-01-04";
export const RUN_WEEKS = 8;
export const TIME_ZONE = "UTC";

export const STATIONS = ["saw", "welder", "paint", "bench"] as const;
export type StationId = (typeof STATIONS)[number];

export const STATION_NAME: Record<StationId, string> = {
  saw: "Saw",
  welder: "Welder",
  paint: "Paint Booth",
  bench: "Assembly Bench"
};

/**
 * A place a person can work: a station, or the second machine of one. Carbon
 * has no machine count on a work center; a second machine is a second work
 * center on the same process, and that is what `<station>-2` is.
 */
export type Place = StationId | `${StationId}-2`;
export const secondOf = (id: StationId): Place => `${id}-2`;
export const isSecond = (place: string): boolean => place.endsWith("-2");
/** The station a place belongs to: its process, and the training it needs. */
export const baseOf = (place: string): StationId => (isSecond(place) ? place.slice(0, -2) : place) as StationId;
export const placeName = (place: string): string => `${STATION_NAME[baseOf(place)] ?? place}${isSecond(place) ? " 2" : ""}`;

/** What one unit is worth: what we pay for a bought item, or what it sells for. */
export const UNIT_VALUE: Record<string, number> = {
  "city-bike": 420,
  "cargo-bike": 760,
  frame: 90,
  "cargo-box": 110,
  wheel: 28,
  tube: 6,
  sheet: 22
};

/**
 * The crew. Each person has a home station and one other station they are
 * trained on; Carbon calls that training an ability.
 */
export const CREW = [
  { id: "asha", name: "Asha", home: "saw", abilities: ["saw", "bench"] },
  { id: "bruno", name: "Bruno", home: "welder", abilities: ["welder", "saw"] },
  { id: "chen", name: "Chen", home: "paint", abilities: ["paint", "welder"] },
  { id: "dara", name: "Dara", home: "bench", abilities: ["bench", "paint"] }
] as const satisfies readonly { id: string; name: string; home: StationId; abilities: readonly StationId[] }[];
export type PersonId = (typeof CREW)[number]["id"];
export const PERSON_NAME = Object.fromEntries(CREW.map((person) => [person.id, person.name])) as Record<PersonId, string>;

/** A person's week: Monday to Saturday, so a Saturday shift has someone to work it. */
const CREW_WEEK = [1, 2, 3, 4, 5, 6].map((dayOfWeek) => ({ dayOfWeek, startTime: "08:00", endTime: "16:00" }));

export const SELLABLE = ["city-bike", "cargo-bike"] as const;
export type SellableId = (typeof SELLABLE)[number];

/**
 * Raise this when the workshop's rules change in a way a saved run would not follow, such as a routing's times:
 * a run saved under another number starts again instead of playing by the old rules.
 */
export const RULES_VERSION = 2;

/** Stations where the machine's own cycle is as long as the hands-on work. */
export const MACHINE_PACED: readonly StationId[] = ["saw", "paint"];

const perPiece = (
  id: string,
  name: string,
  processId: StationId,
  hours: number,
  setupHours = 0
): ScenarioRoutingStep => ({
  // At the saw and in the paint booth the machine sets the pace, so a helper does not shorten the step:
  // Carbon takes the longer of labor and machine time. Welding and assembly are hand work, which two people share.
  ...(MACHINE_PACED.includes(processId) ? { machineTime: hours, machineUnit: "Hours/Piece" as const } : { machineTime: 0, machineUnit: "Total Hours" as const }),
  id,
  name,
  processId,
  order: "After Previous",
  setupTime: setupHours,
  setupUnit: "Total Hours",
  laborTime: hours,
  laborUnit: "Hours/Piece"
});

const lotForLot = { reorderingPolicy: "Demand-Based Reorder" as const };

/**
 * The bike workshop a run starts in: two bikes, two made components, three
 * bought ones, four stations and enough stock for the first orders. The sales
 * forecast arrives later, in week `FORECAST_FROM_WEEK`.
 */
export function startingScenario(): Scenario {
  return emptyScenario(START_DAY, {
    timeZone: TIME_ZONE,
    // MRP looks past the last week so that late orders still get components.
    weeks: RUN_WEEKS + 4,
    items: [
      scenarioItem({
        id: "city-bike",
        name: "City Bike",
        replenishment: "Make",
        leadTimeDays: 7,
        onHand: 0,
        policy: lotForLot,
        bom: [
          { itemId: "frame", quantity: 1 },
          { itemId: "wheel", quantity: 2 }
        ],
        routing: [perPiece("assemble", "Assemble", "bench", 3.5)]
      }),
      scenarioItem({
        id: "cargo-bike",
        name: "Cargo Bike",
        replenishment: "Make",
        leadTimeDays: 7,
        onHand: 0,
        policy: lotForLot,
        bom: [
          { itemId: "frame", quantity: 1 },
          { itemId: "cargo-box", quantity: 1 },
          { itemId: "wheel", quantity: 2 }
        ],
        routing: [perPiece("assemble", "Assemble", "bench", 6)]
      }),
      scenarioItem({
        id: "frame",
        name: "Frame",
        replenishment: "Make",
        leadTimeDays: 7,
        onHand: 14,
        policy: lotForLot,
        bom: [{ itemId: "tube", quantity: 4 }],
        routing: [
          perPiece("cut", "Cut", "saw", 1),
          perPiece("weld", "Weld", "welder", 3.25),
          perPiece("paint", "Paint", "paint", 1.5, 2)
        ]
      }),
      scenarioItem({
        id: "cargo-box",
        name: "Cargo Box",
        replenishment: "Make",
        leadTimeDays: 7,
        onHand: 6,
        policy: lotForLot,
        bom: [{ itemId: "sheet", quantity: 2 }],
        routing: [
          perPiece("cut", "Cut", "saw", 1.5),
          perPiece("weld", "Weld", "welder", 4.5),
          perPiece("paint", "Paint", "paint", 2, 2)
        ]
      }),
      scenarioItem({
        id: "wheel",
        name: "Wheel",
        leadTimeDays: 7,
        onHand: 40,
        policy: { ...lotForLot, orderMultiple: 4, minimumOrderQuantity: 8 }
      }),
      scenarioItem({
        id: "tube",
        name: "Steel Tube",
        leadTimeDays: 7,
        onHand: 48,
        policy: { ...lotForLot, orderMultiple: 12 }
      }),
      scenarioItem({
        id: "sheet",
        name: "Sheet Metal",
        leadTimeDays: 14,
        onHand: 12,
        policy: { ...lotForLot, minimumOrderQuantity: 6 }
      })
    ],
    processes: STATIONS.map((id) => ({
      id,
      name: STATION_NAME[id],
      workCenterIds: [id],
      requiresAbility: true
    })),
    people: CREW.map((person) => ({
      id: person.id,
      name: person.name,
      abilities: [...person.abilities],
      shifts: CREW_WEEK
    })),
    // A station with nobody at it makes nothing.
    requiresStaffing: true,
    workCenters: STATIONS.map((id) => ({
      id,
      name: STATION_NAME[id],
      alwaysOn: false,
      shifts: []
    })),
    // No forecast and no trucks yet: the first tickets come from the first order alone.
    forecasts: [],
    purchaseOrders: []
  });
}

/** The week (0 is the first) in which the sales forecast arrives. */
export const FORECAST_FROM_WEEK = 2;

/**
 * The sales forecast, as it stands on the Monday it arrives. Its first bucket
 * is three weeks out, so the work it asks for comes one layer a week: parts to
 * buy first, then frames and boxes to make, then bikes.
 */
export function salesForecast(): Scenario["forecasts"] {
  return Array.from({ length: RUN_WEEKS - FORECAST_FROM_WEEK + 2 }, (_, i) => [
    { itemId: "city-bike", week: i + 3, quantity: 6 },
    { itemId: "cargo-bike", week: i + 3, quantity: 3 }
  ]).flat();
}
