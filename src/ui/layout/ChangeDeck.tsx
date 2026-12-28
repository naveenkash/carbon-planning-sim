// SPDX-License-Identifier: AGPL-3.0-only
import { OVERTIME_FEE } from "../../game/economy.ts";
import { placeName } from "../../game/world.ts";
import { away } from "../common/away.ts";
import { money } from "../common/format.ts";
import {
  IconAlert,
  IconBack,
  IconCheck,
  IconDot,
  IconFold,
  IconForward,
  IconGrip,
  IconPlay
} from "../common/icons.tsx";
import { Lesson } from "../plan/Lesson.tsx";
import { DEFAULT_TIP, TIPS } from "../screen/constants.ts";
import { useScreen } from "../screen/screen.tsx";
import { SHORT_EFFECTS, toneOf } from "../screen/trail.ts";

export function ChangeDeck() {
  const {
    adviceBy,
    adviceImproving,
    adviceTaken,
    agent,
    askAgent,
    allEffects,
    chaosText,
    drag,
    dueNow,
    fees,
    goTo,
    logOpen,
    mode,
    planTab,
    refused,
    run,
    setAllEffects,
    setLogOpen,
    setPanels,
    setPlanTab,
    shortOfCrew,
    state,
    step,
    stepTab,
    stepsRef,
    suggested,
    takeAdvice,
    trail,
    weekNumber
  } = useScreen();
  return (
    <footer className="deck" {...away(mode !== "plan")}>
      <section className="log paper" aria-label="What your last move changed">
        <div className="log-head">
          <span className="log-name">Your changes</span>
          {trail.steps.length === 0 ? (
            <span className="count">Each change you make this week is listed here</span>
          ) : (
            <ol className="steps" ref={stepsRef}>
              {Array.from({ length: trail.steps.length + 1 }, (_, i) => {
                const told = i === 0 ? null : trail.steps[i - 1]!.said;
                return (
                  <li key={i}>
                    <button
                      className={`${i === trail.at ? "at" : i < trail.at ? "past" : "undone"} ${told ? toneOf(told) : "plain"}`}
                      data-tip={
                        told
                          ? `${i > trail.at ? "Undone. Put back" : "Go to"} change ${i}: ${told.verb.toLowerCase()}, ${told.title}`
                          : "Go back to Monday morning, before any change"
                      }
                      aria-label={told ? `Change ${i}: ${told.verb}, ${told.title}` : "Start of the week"}
                      aria-current={i === trail.at ? "step" : undefined}
                      onClick={() => goTo(i)}
                    >
                      {told ? <b>{i}</b> : null}
                      <span>{told ? told.verb : "Start"}</span>
                    </button>
                  </li>
                );
              })}
            </ol>
          )}
          <div className="log-acts">
            {suggested.length > 0 && !adviceTaken ? (
              <button
                className="ib text plan"
                data-tip="Plans the week as suggested, in place of your changes; the Planner page lists the changes first."
                onClick={takeAdvice}
              >
                Apply plan
                <b>{suggested.length}</b>
                {adviceImproving && <i className="busy" aria-label="Still looking for a better plan" />}
              </button>
            ) : (
              adviceBy === "nobody" && (
                <button
                  className="ib text plan"
                  data-tip={
                    agent?.status === "working"
                      ? "The agent is planning; open the Planner page to watch it work."
                      : "Asks the AI agent to plan this week; it changes nothing until you apply its plan."
                  }
                  onClick={() => {
                    setPanels(true);
                    setPlanTab("planner");
                    if (agent?.status !== "working") askAgent();
                  }}
                >
                  {agent?.status === "working" ? "Agent planning" : "Ask the agent"}
                  {agent?.status === "working" && <i className="busy" aria-label="The agent is planning" />}
                </button>
              )
            )}
            <button
              className="ib text"
              data-tip="Take back your last change. The plan and the floor go back with it. (←)"
              disabled={trail.at === 0}
              onClick={() => goTo(trail.at - 1)}
            >
              <IconBack />
              Undo
            </button>
            <button
              className="ib text"
              data-tip="Put back the change you undid (→)"
              disabled={trail.at === trail.steps.length}
              onClick={() => goTo(trail.at + 1)}
            >
              Redo
              <IconForward />
            </button>
            <button
              className={`ib fold ${logOpen ? "" : "shut"}`}
              data-tip={logOpen ? "Fold this panel away to see more of the floor" : "Open this panel again"}
              aria-label={logOpen ? "Fold the change panel away" : "Open the change panel"}
              aria-expanded={logOpen}
              onClick={() => setLogOpen(!logOpen)}
            >
              <IconFold />
            </button>
          </div>
        </div>
        <div className="log-fold" {...away(!logOpen)}>
          <div>
            {step ? (
              <div className="log-body" key={`${trail.at}:${step.said.title}`}>
                <header className="log-title">
                  <span className="verb chip">{step.said.verb}</span>
                  <h2>{step.said.title}</h2>
                  <span className="count">
                    Change {trail.at} of {trail.steps.length}
                  </span>
                </header>
                {(step.said.because || (stepTab && planTab !== stepTab)) && (
                  <div className="log-why">
                    {step.said.because && (
                      <p>
                        <b>Why the planner suggested it</b>
                        {step.said.because}
                      </p>
                    )}
                    {stepTab && planTab !== stepTab && (
                      <button
                        className="act"
                        data-tip="Open the page where this change shows"
                        onClick={() => setPlanTab(stepTab)}
                      >
                        Show it on the {stepTab === "jobs" ? "Jobs" : stepTab === "people" ? "People" : "Tickets"} page
                      </button>
                    )}
                  </div>
                )}
                <section>
                  <h3>What it changed</h3>
                  <ul className="effects">
                    {(allEffects ? step.said.effects : step.said.effects.slice(0, SHORT_EFFECTS)).map((effect, i) => (
                      <li key={i} className={effect.tone} style={{ animationDelay: `${0.08 + i * 0.05}s` }}>
                        <i>
                          {effect.tone === "good" ? <IconCheck /> : effect.tone === "bad" ? <IconAlert /> : <IconDot />}
                        </i>
                        <span>{effect.label}</span>
                        <strong>
                          {effect.text}
                          {effect.was !== undefined && <small>was {effect.was}</small>}
                        </strong>
                      </li>
                    ))}
                  </ul>
                  {step.said.effects.length > SHORT_EFFECTS && (
                    <button className="act more" aria-expanded={allEffects} onClick={() => setAllEffects(!allEffects)}>
                      {allEffects ? "Show less" : `Show ${step.said.effects.length - SHORT_EFFECTS} more`}
                    </button>
                  )}
                </section>
                {step.said.lesson && (
                  <section className="why">
                    <h3>The rule behind it</h3>
                    <Lesson key={step.said.lesson} text={step.said.lesson} />
                  </section>
                )}
              </div>
            ) : (
              <div className="log-body solo" key={`start:${state.week}`}>
                <div>
                  <span className="verb">{chaosText ? "This week" : `Monday, week ${weekNumber}`}</span>
                  <h2>
                    {chaosText ??
                      (dueNow.length > 0
                        ? `${dueNow.length} ${dueNow.length === 1 ? "thing" : "things"} to make or buy this week`
                        : "Nothing to make or buy this week")}
                  </h2>
                  <p>{TIPS[state.week] ?? DEFAULT_TIP}</p>
                </div>
              </div>
            )}
          </div>
        </div>
        {refused && (
          <p className="refusal" key={refused}>
            {refused}
          </p>
        )}
      </section>
      <div className="dockbar paper">
        <div className="tokens">
          <small data-tip="Drag a shift onto a station, or click a station’s name in the bar at the top">
            Overtime
          </small>
          <span
            className="token"
            data-tip="Drag onto a station: it also opens on Saturday this week"
            {...drag("shift", "saturday")}
          >
            <IconGrip />
            Saturday <b>{money(OVERTIME_FEE.saturday)}</b>
          </span>
          <span
            className="token"
            data-tip="Drag onto a station: it stays open until 22:00 on weekdays this week"
            {...drag("shift", "evening")}
          >
            <IconGrip />
            Evenings <b>{money(OVERTIME_FEE.evening)}</b>
          </span>
        </div>
        <div className="go-side">
          <div className="fees">
            {dueNow.length > 0 ? (
              <button
                className="warn"
                data-tip="Open the Tickets page to do them"
                onClick={() => setPlanTab("materials")}
              >
                {dueNow.length} {dueNow.length === 1 ? "ticket" : "tickets"} not done yet
              </button>
            ) : shortOfCrew.length > 0 ? (
              <button
                className="warn"
                data-tip="Open the People page to assign someone"
                onClick={() => setPlanTab("people")}
              >
                {placeName(shortOfCrew[0]!)} short of crew
              </button>
            ) : (
              <span>Extra costs this week</span>
            )}
            <b>
              {(dueNow.length > 0 || shortOfCrew.length > 0) && <small>Extra costs</small>}
              {money(fees)}
            </b>
          </div>
          <button
            className="btn go"
            data-tip="Runs the week with your plan, as Carbon would schedule it. A week that has run cannot be undone."
            onClick={run}
          >
            Run the week
            <IconPlay />
          </button>
        </div>
      </div>
    </footer>
  );
}
