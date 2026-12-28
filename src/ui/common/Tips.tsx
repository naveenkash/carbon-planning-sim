// SPDX-License-Identifier: AGPL-3.0-only
import { useEffect, useRef, useState } from "react";

/** `side` is set for a control in a side panel: its tip opens beside the panel, so it covers none of the panel. */
type Tip = { text: string; x: number; y: number; below: boolean; side?: "left" | "right" };
const WAIT_MS = 280;

/**
 * Shows what a control does when the pointer rests on it or it takes focus.
 * Any element with a `data-tip` attribute gets one; nothing else is needed.
 */
export function Tips() {
  const [tip, setTip] = useState<Tip | null>(null);
  const timer = useRef(0);

  useEffect(() => {
    let over: Element | null = null;
    const show = (target: EventTarget | null) => {
      const element = target instanceof Element ? target.closest("[data-tip]") : null;
      if (element === over) return;
      over = element;
      window.clearTimeout(timer.current);
      if (!element) {
        setTip(null);
        return;
      }
      timer.current = window.setTimeout(() => {
        const box = element.getBoundingClientRect();
        const rail = element.closest(".rail")?.getBoundingClientRect();
        if (rail) {
          const left = rail.left > window.innerWidth / 2;
          setTip({
            text: element.getAttribute("data-tip") ?? "",
            x: left ? rail.left - 8 : rail.right + 8,
            y: Math.min(window.innerHeight - 40, Math.max(40, box.top + box.height / 2)),
            below: false,
            side: left ? "left" : "right"
          });
          return;
        }
        const below = box.top < 90;
        setTip({
          text: element.getAttribute("data-tip") ?? "",
          x: Math.min(window.innerWidth - 140, Math.max(140, box.left + box.width / 2)),
          y: below ? box.bottom + 8 : box.top - 8,
          below
        });
      }, WAIT_MS);
    };
    const onOver = (event: Event) => show(event.target);
    const hide = () => show(null);
    document.addEventListener("pointerover", onOver);
    document.addEventListener("focusin", onOver);
    document.addEventListener("pointerdown", hide);
    document.addEventListener("focusout", hide);
    document.addEventListener("dragstart", hide);
    return () => {
      window.clearTimeout(timer.current);
      document.removeEventListener("pointerover", onOver);
      document.removeEventListener("focusin", onOver);
      document.removeEventListener("pointerdown", hide);
      document.removeEventListener("focusout", hide);
      document.removeEventListener("dragstart", hide);
    };
  }, []);

  if (!tip?.text) return null;
  return (
    <div
      className={`tip-bubble ${tip.below ? "below" : ""} ${tip.side ?? ""}`}
      role="tooltip"
      style={{ left: tip.x, top: tip.y }}
    >
      {tip.text}
    </div>
  );
}
