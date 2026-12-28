// SPDX-License-Identifier: AGPL-3.0-only
import type { Beat, StepWork } from "../../floor/story.ts";
import { Hours, Qty } from "../common/Value.tsx";

/** A line's title, with the job it is about set heavier than what happened to it. */
export function BeatTitle({ beat }: { beat: Pick<Beat, "title" | "subject"> }) {
  const { title, subject } = beat;
  if (!subject || !title.startsWith(subject)) return <>{title}</>;
  return (
    <>
      <b className="who">{subject}</b>
      {title.slice(subject.length)}
    </>
  );
}

/** A job step's work, set out as two short rows: what is done, and how long it takes. */
export function BeatWork({ work }: { work: StepWork }) {
  const { step, made, hours, people } = work;
  return (
    <dl className="pairs beat-facts">
      <dt>Work</dt>
      <dd>{made ? <Qty n={made.quantity} name={`${step} · ${made.name}`} /> : step}</dd>
      {hours !== undefined && (
        <>
          <dt>Takes</dt>
          <dd>
            <Hours value={hours} />
            {made && made.quantity > 1 && (
              <span className="each">
                <Hours value={hours / made.quantity} /> each
              </span>
            )}
            {people && <span className="each">{people} people</span>}
          </dd>
        </>
      )}
    </dl>
  );
}
