// SPDX-License-Identifier: AGPL-3.0-only
import { away } from "../common/away.ts";
import { useScreen } from "../screen/screen.tsx";
import { WORDS } from "./Coach.tsx";

export function WordsDialog() {
  const { setWords, words } = useScreen();
  return (
    <div className={`scrim ${words ? "open" : ""}`} {...away(!words)} onClick={() => setWords(false)}>
      <div
        className="ask words paper"
        role="dialog"
        aria-label="Words used in the game"
        onClick={(event) => event.stopPropagation()}
      >
        <h1>Words used here</h1>
        <p>Each word in one sentence. Carbon uses the same words.</p>
        <dl>
          {WORDS.map(([word, meaning]) => (
            <div key={word}>
              <dt>{word}</dt>
              <dd>{meaning}</dd>
            </div>
          ))}
        </dl>
        <div className="actions">
          <button className="btn big" onClick={() => setWords(false)}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
