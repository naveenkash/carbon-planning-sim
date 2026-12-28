// SPDX-License-Identifier: AGPL-3.0-only
import { useRef } from "react";
import { away } from "../common/away.ts";
import { useScreen } from "../screen/screen.tsx";
import { randomSeed } from "../screen/storage.ts";

/** Asks before a run is given up: to play this shop again from week 1, or to open a new shop. */
export function NewRunDialog() {
  const { asking, newRun, setAsking, state } = useScreen();
  // The words stay as they were while the dialog fades out.
  const shown = useRef<"reset" | "new">("new");
  if (asking) shown.current = asking;
  const reset = shown.current === "reset";
  return (
    <div className={`scrim ${asking ? "open" : ""}`} {...away(!asking)} onClick={() => setAsking(false)}>
      <div
        className="ask paper"
        role="alertdialog"
        aria-label={reset ? "Go back to week 1" : "Start a new run"}
        onClick={(event) => event.stopPropagation()}
      >
        <h1>{reset ? "Go back to week 1?" : "Start a new run?"}</h1>
        <p>
          {reset
            ? "Every plan and every week you played will be lost. The same shop opens again, with the same customers and orders."
            : "This run will be lost. A new shop opens with new customers."}
        </p>
        <div className="actions">
          <button className="btn quiet big" onClick={() => setAsking(false)}>
            Keep playing
          </button>
          <button className="btn big" onClick={() => newRun(reset ? state.seed : randomSeed())}>
            {reset ? "Back to week 1" : "New run"}
          </button>
        </div>
      </div>
    </div>
  );
}
