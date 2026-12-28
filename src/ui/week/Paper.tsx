// SPDX-License-Identifier: AGPL-3.0-only
import { type CSSProperties, type ReactNode, useId, useState } from "react";
import { Count } from "../common/Count.tsx";
import "./paper.css";

export type PaperProps = {
  /** The week that ran, counted from 1. */
  week: number;
  /** The day the paper comes out, as the game writes days. */
  dateLabel: string;
  /** What decided the week, in one line. */
  headline: string;
  /** One or two sentences under the headline. */
  standfirst: string;
  tone: "good" | "bad" | "plain";
  cash: { before: number; after: number };
  goodwill: { before: number; after: number };
  /** Two to four small boxed figures. */
  facts: { label: string; value: string; tone?: "good" | "bad" }[];
  /** The player's week beside the planner's own. */
  versus: { verdict: "ahead" | "level" | "behind"; text: string } | null;
  /** What customers said: none to three. */
  quotes: { name: string; line: string; tone: "good" | "bad" | "plain"; face: ReactNode }[];
  /** The detailed breakdown. It waits, folded, behind "The full story". */
  children?: ReactNode;
  /** The buttons at the foot of the page. */
  actions: ReactNode;
};

/** Dollars as the rest of the game writes them: whole, with a real minus sign in front. */
const money = (value: number) => `${value < 0 ? "−" : ""}$${Math.abs(Math.round(value)).toLocaleString("en-US")}`;
const whole = (value: number) => String(Math.round(value));
const VERSUS_TITLE = {
  ahead: "Ahead of the planner",
  level: "Level with the planner",
  behind: "Behind the planner"
} as const;

/** Each part of the page comes in a moment after the one above it. */
const turn = (index: number) => ({ "--paper-i": index }) as CSSProperties;

function Figure({
  label,
  was,
  now,
  format
}: {
  label: string;
  was: number;
  now: number;
  format: (value: number) => string;
}) {
  const change = Math.round(now) - Math.round(was);
  return (
    <div className="paper-figure">
      <small>{label}</small>
      <Count value={now} format={format} className={`num paper-now ${now < 0 ? "bad" : ""}`} />
      <span className="paper-was num">
        {format(was)} <i aria-hidden="true">→</i> {format(now)}
        {change !== 0 && (
          <b className={change > 0 ? "good" : "bad"}>
            {change > 0 ? "+" : "−"}
            {format(Math.abs(change)).replace("−", "")}
          </b>
        )}
      </span>
    </div>
  );
}

/** The week's result, laid out as the front page of the shop's own paper. */
export function Paper({
  week,
  dateLabel,
  headline,
  standfirst,
  tone,
  cash,
  goodwill,
  facts,
  versus,
  quotes,
  children,
  actions
}: PaperProps) {
  const [open, setOpen] = useState(false);
  const story = useId();
  let step = 0;
  return (
    <article className={`paper-page paper-${tone}`} aria-label={`Week ${week} result`}>
      <div className="paper-scroll">
        <header className="paper-mast" style={turn(step++)}>
          <h2>The Shop Floor Weekly</h2>
          <p>
            <span>Week {week}</span>
            <span>{dateLabel}</span>
          </p>
        </header>

        <div className="paper-lead" style={turn(step++)}>
          <h3>{headline}</h3>
          <p>{standfirst}</p>
        </div>

        <div className="paper-figures" style={turn(step++)}>
          <Figure label="Cash" was={cash.before} now={cash.after} format={money} />
          <Figure label="Goodwill" was={goodwill.before} now={goodwill.after} format={whole} />
        </div>

        {facts.length > 0 && (
          <dl className="paper-facts" style={turn(step++)}>
            {facts.map((fact) => (
              <div key={fact.label}>
                <dt>{fact.label}</dt>
                <dd className={`num ${fact.tone ?? ""}`}>{fact.value}</dd>
              </div>
            ))}
          </dl>
        )}

        {versus && (
          <div
            className={`paper-versus paper-${versus.verdict}`}
            style={turn(step++)}
            data-tip="The planner plays the same week beside you: it starts every ticket on its day and does nothing else."
          >
            <svg
              width="22"
              height="24"
              viewBox="0 0 22 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinejoin="round"
              strokeLinecap="round"
              aria-hidden="true"
            >
              <path d="M3 21V10a8 8 0 0116 0v11l-2.7-2.2L13.7 21 11 18.8 8.3 21l-2.6-2.2z" />
              <path d="M8.2 10.4v1.4M13.8 10.4v1.4" />
            </svg>
            <p>
              <strong>{VERSUS_TITLE[versus.verdict]}</strong>
              {versus.text}
            </p>
          </div>
        )}

        {quotes.length > 0 && (
          <ul className="paper-quotes" style={turn(step++)}>
            {quotes.map((quote) => (
              <li key={`${quote.name}:${quote.line}`} className={`paper-${quote.tone}`}>
                <span className="paper-face">{quote.face}</span>
                <blockquote>
                  <p>“{quote.line}”</p>
                  <cite>{quote.name}</cite>
                </blockquote>
              </li>
            ))}
          </ul>
        )}

        {children && (
          <section className="paper-story" style={turn(step++)}>
            <button className="paper-more" aria-expanded={open} aria-controls={story} onClick={() => setOpen(!open)}>
              <span>The full story</span>
              <i aria-hidden="true" />
            </button>
            <div id={story} className={`paper-fold ${open ? "open" : ""}`} aria-hidden={!open}>
              <div>{children}</div>
            </div>
          </section>
        )}
      </div>
      <footer className="paper-actions">{actions}</footer>
    </article>
  );
}
