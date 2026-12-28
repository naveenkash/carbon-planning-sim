// SPDX-License-Identifier: AGPL-3.0-only
import { money } from "../common/format.ts";
import { IconAlert, IconCheck, IconDot } from "../common/icons.tsx";
import { useScreen } from "../screen/screen.tsx";
import "./planner.css";

/**
 * The planning agent's page. The player asks it to plan the week, watches what it tries, and reads its plan
 * change by change before taking it. Nothing is changed by asking or by reading.
 */
export function PlannerTab() {
  const {
    adviceBy,
    adviceImproving,
    advicePreview,
    adviceTaken,
    agent,
    askAgent,
    fees,
    planByRules,
    planning,
    stopAgent,
    takeAdvice,
    trail
  } = useScreen();
  const steps = advicePreview?.steps ?? [];
  const working = agent?.status === "working";
  const trace = agent && agent.steps.length > 0 && (
    <ol className="agent-steps">
      {agent.steps.map((step, i) => (
        <li key={i} className={step.found ? "" : "now"}>
          <span>{step.note}</span>
          {step.found && <small>{step.found}</small>}
        </li>
      ))}
    </ol>
  );

  if (adviceBy === "nobody") {
    return (
      <>
        <h2 className="sec">Planning agent {working && <b>at work</b>}</h2>
        {working ? (
          <>
            <p className="sec-note">
              The agent is reading the week and trying plans on a copy of it. Nothing on your table changes.
            </p>
            {trace || <p className="agent-wait">Reading the orders, the stock and the crew…</p>}
            <div className="agent-acts">
              <button className="btn quiet" data-tip="Stop the agent and keep the week as it is" onClick={stopAgent}>
                Stop
              </button>
            </div>
          </>
        ) : (
          <>
            <p className="sec-note">
              {agent?.status === "failed"
                ? agent.error
                : "An AI agent can plan this week for you. It reads the orders, the stock and the crew, tries plans on a copy of the week with Carbon’s planner and scheduler, and suggests the one it would run."}
            </p>
            {agent?.status === "failed" && trace}
            <div className="agent-acts">
              <button
                className="btn big"
                data-tip="The agent takes a minute or two, and changes nothing until you apply its plan."
                disabled={!planning}
                onClick={askAgent}
              >
                {agent?.status === "failed" ? "Ask again" : "Ask the agent to plan"}
              </button>
              {agent?.status === "failed" && (
                <button
                  className="btn quiet big"
                  data-tip="Plans the week with the game’s own fixed rules, without the agent."
                  onClick={planByRules}
                >
                  Plan by the rules
                </button>
              )}
            </div>
          </>
        )}
      </>
    );
  }

  return (
    <>
      <h2 className="sec">
        {adviceBy === "agent" ? "The agent’s plan" : "Plan by the rules"}{" "}
        <b>
          {steps.length} {steps.length === 1 ? "change" : "changes"}
        </b>
      </h2>
      <p className="sec-note">
        {adviceBy === "agent" ? agent?.summary : "The game’s own fixed rules planned this week, without the agent."}
        {adviceImproving && " Still looking for a better plan."}
      </p>
      {steps.length === 0 && <p className="sec-note">It would leave this week as it is.</p>}
      <ol className="planner-list">
        {steps.map(({ said, why }, i) => {
          // The change that matters most reads first: what it hurt, then a job's due date, or else what it helped.
          const effect =
            said.effects.find((each) => each.tone === "bad") ??
            said.effects.find((each) => each.label === "Due date") ??
            said.effects.find((each) => each.tone === "good") ??
            said.effects.find((each) => each.label !== "Starts" && each.label !== "Finishes");
          const starts = said.effects.find((each) => each.label === "Starts")?.text;
          const finishes = said.effects.find((each) => each.label === "Finishes")?.text;
          return (
            <li key={i} style={{ animationDelay: `${Math.min(i, 12) * 0.03}s` }}>
              <header>
                <b>{i + 1}</b>
                <span className="verb chip">{said.verb}</span>
              </header>
              <strong>{said.title}</strong>
              {(why || said.because) && <p>{why || said.because}</p>}
              {starts && finishes && (
                <span className="planner-when" data-tip="When its first step starts and its last step ends.">
                  <span>
                    <i>Starts</i> {starts}
                  </span>
                  <span>
                    <i>Finishes</i> {finishes}
                  </span>
                </span>
              )}
              {effect && (
                <span className={`planner-effect ${effect.tone}`}>
                  <i>{effect.tone === "good" ? <IconCheck /> : effect.tone === "bad" ? <IconAlert /> : <IconDot />}</i>
                  {effect.label}: {effect.text}
                </span>
              )}
            </li>
          );
        })}
      </ol>
      {adviceBy === "agent" && trace && (
        <details className="agent-how">
          <summary>How the agent got there ({agent!.steps.length} steps)</summary>
          {trace}
        </details>
      )}
      <footer className="planner-foot">
        {advicePreview && steps.length > 0 && (
          <span>
            Extra costs this week <b>{money(advicePreview.fees)}</b>
            {advicePreview.fees !== fees && <small>now {money(fees)}</small>}
          </span>
        )}
        {trail.steps.length > 0 && !adviceTaken && steps.length > 0 && <span>Takes the place of your changes.</span>}
        <div className="agent-acts">
          {steps.length > 0 && (
            <button
              className="btn big"
              data-tip="Makes these changes; each one is then in your list and can be undone."
              disabled={adviceTaken || !planning}
              onClick={takeAdvice}
            >
              {adviceTaken ? "Plan applied" : "Apply plan"}
            </button>
          )}
          <button
            className="btn quiet big"
            data-tip="Has the agent plan this week again from the start."
            disabled={!planning}
            onClick={askAgent}
          >
            Ask again
          </button>
        </div>
      </footer>
    </>
  );
}
