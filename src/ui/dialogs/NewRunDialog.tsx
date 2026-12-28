// SPDX-License-Identifier: AGPL-3.0-only
import { away } from "../common/away.ts";
import { useScreen } from "../screen/screen.tsx";
import { randomSeed } from "../screen/storage.ts";

export function NewRunDialog() {
  const { asking, newRun, setAsking } = useScreen();
  return (
    <div className={`scrim ${asking ? "open" : ""}`} {...away(!asking)} onClick={() => setAsking(false)}>
      <div
        className="ask paper"
        role="alertdialog"
        aria-label="Start a new run"
        onClick={(event) => event.stopPropagation()}
      >
        <h1>Start a new run?</h1>
        <p>This run will be lost. A new shop opens with new customers.</p>
        <div className="actions">
          <button className="btn quiet big" onClick={() => setAsking(false)}>
            Keep playing
          </button>
          <button className="btn big" onClick={() => newRun(randomSeed())}>
            New run
          </button>
        </div>
      </div>
    </div>
  );
}
