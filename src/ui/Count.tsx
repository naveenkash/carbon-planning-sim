// SPDX-License-Identifier: AGPL-3.0-only
import { useEffect, useRef } from "react";

type Props = { value: number; format: (value: number) => string; className?: string };

const SECONDS = 0.7;

/** A number that counts to its new value instead of switching to it. */
export function Count({ value, format, className }: Props) {
  const element = useRef<HTMLSpanElement>(null);
  const shown = useRef(value);
  const formatter = useRef(format);
  formatter.current = format;

  useEffect(() => {
    const from = shown.current;
    if (from === value) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      shown.current = value;
      if (element.current) element.current.textContent = formatter.current(value);
      return;
    }
    const began = performance.now();
    let handle = requestAnimationFrame(function step(now) {
      const k = Math.min(1, (now - began) / 1000 / SECONDS);
      const eased = 1 - (1 - k) ** 4;
      shown.current = k === 1 ? value : from + (value - from) * eased;
      if (element.current) element.current.textContent = formatter.current(shown.current);
      if (k < 1) handle = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(handle);
  }, [value]);

  return (
    <span ref={element} className={className}>
      {format(shown.current)}
    </span>
  );
}
