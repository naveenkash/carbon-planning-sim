// SPDX-License-Identifier: AGPL-3.0-only
// The page's own labels, pinned to their places in the scene.
import { place } from "./maths.ts";
import type { Stage } from "./stage.ts";

const WALL_HEIGHT = 4.6;

/** Pins the page's labels to their places in the scene. */
export function pinLabels(stage: Stage) {
  for (const element of stage.overlay.querySelectorAll<HTMLElement>("[data-anchor]")) {
    const spot = stage.spotOf(element.dataset.anchor ?? "");
    if (!spot) continue;
    const at = stage.project(place(spot[0], spot[1], WALL_HEIGHT - 0.6));
    element.style.transform = `translate3d(${at.x.toFixed(1)}px, ${at.y.toFixed(1)}px, 0) translate(-50%, -100%)`;
    element.style.visibility = at.shown ? "visible" : "hidden";
  }
}
