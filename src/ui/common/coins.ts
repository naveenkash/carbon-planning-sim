// SPDX-License-Identifier: AGPL-3.0-only
import { sound } from "../../sound/sound.ts";

/** The Plan page a move shows up on, so the game can point there. */
/**
 * Money seen moving: coins fly from where it was earned to the cash counter, or from the counter
 * to where it was spent. Nothing flies for someone who asked for less motion.
 */
export function flyCoins(spot: { x: number; y: number } | null, amount: number) {
  const till = document.querySelector<HTMLElement>(".stat")?.getBoundingClientRect();
  if (!spot || !till || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const bank = { x: till.left + till.width / 2, y: till.top + till.height / 2 };
  const [from, to] = amount > 0 ? [spot, bank] : [bank, spot];
  const count = Math.min(9, Math.max(3, Math.round(Math.abs(amount) / 160)));
  for (let i = 0; i < count; i++) {
    const coin = document.createElement("i");
    coin.className = `coin ${amount > 0 ? "in" : "out"}`;
    document.body.append(coin);
    const sway = (i - (count - 1) / 2) * 16;
    const run = coin.animate(
      [
        { transform: `translate(${from.x}px, ${from.y}px) scale(0.3)`, opacity: 0 },
        { transform: `translate(${from.x + sway}px, ${from.y - 46}px) scale(1)`, opacity: 1, offset: 0.22 },
        {
          transform: `translate(${(from.x + to.x) / 2 + sway}px, ${Math.min(from.y, to.y) - 30}px) scale(1)`,
          opacity: 1,
          offset: 0.6
        },
        { transform: `translate(${to.x}px, ${to.y}px) scale(0.4)`, opacity: 0.2 }
      ],
      { duration: 950, delay: i * 70, easing: "cubic-bezier(0.3, 0.7, 0.2, 1)", fill: "both" }
    );
    run.onfinish = () => {
      coin.remove();
      if (amount > 0) sound.play("coin");
    };
  }
}
