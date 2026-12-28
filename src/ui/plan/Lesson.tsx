// SPDX-License-Identifier: AGPL-3.0-only
import { useState } from "react";

/** Takes a part of the screen that has slid away out of reach of the mouse and keyboard. */
/** A rule in at most two sentences. The rest waits behind "More", so the panel stays short. */
export function Lesson({ text }: { text: string }) {
  const [all, setAll] = useState(false);
  const sentences = text.match(/[^.!?]+[.!?]+(\s|$)/g) ?? [text];
  const short = sentences.slice(0, 2).join("").trim();
  const more = sentences.length > 2;
  return (
    <p>
      {all || !more ? text : short}
      {more && (
        <>
          {" "}
          <button className="act" aria-expanded={all} onClick={() => setAll(!all)}>
            {all ? "Less" : "More"}
          </button>
        </>
      )}
    </p>
  );
}
