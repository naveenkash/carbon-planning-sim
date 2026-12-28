// SPDX-License-Identifier: AGPL-3.0-only
// Numbers and names more than one part of the scene uses.
import type { StationState } from "../playback.ts";

export const STATES: StationState[] = ["idle", "running", "down"];
/** How near a station's middle the pointer must be, on the floor, to mean that station: metres. */
export const STATION_REACH = 2.5;

/** Set once the player has dragged the view, so the "Drag to look around" hint stays away. */
export const LOOKED_KEY = "due-date:looked";
export const CARRIED_KEY = "due-date:carried";
