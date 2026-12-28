// SPDX-License-Identifier: AGPL-3.0-only
import { dayLabel } from "../../game/dates.ts";
import { RUSH_FEE } from "../../game/economy.ts";
import { DEADLINE_MEANS, DEADLINE_NAME, orderFedBy } from "../../game/explain.ts";
import { DEADLINE_TYPES, MAX_PRIORITY } from "../../game/game.ts";
import { count, duration } from "../../game/words.ts";
import { money, nth } from "../common/format.ts";
import { DEADLINE_SHORT, QUEUE_RULE } from "../common/stations.ts";
import { Hours, Qty } from "../common/Value.tsx";
import { useScreen } from "../screen/screen.tsx";

export function JobsTab() {
  const {
    dropJob,
    floor,
    glow,
    itemName,
    jobDrag,
    jobOpen,
    jobOver,
    linkedJobs,
    placeBefore,
    planning,
    play,
    queue,
    schedule,
    setJobDrag,
    setJobOpen,
    setJobOver,
    state,
    stationsOf,
    today
  } = useScreen();
  return (
    <>
      <h2 className="sec">
        Floor queue <b>{state.scenario.jobs.length}</b>
      </h2>
      <p className="sec-note">The jobs you started, in the order the stations take them.</p>
      {state.scenario.jobs.length === 0 && <p className="empty">No jobs yet. Press Start job on a MAKE ticket.</p>}
      {queue.map((jobId, index) => {
        const job = state.scenario.jobs.find((j) => j.id === jobId);
        if (!job) return null;
        return (
          <article
            key={job.id}
            className={`row job ${job.deadlineType === "ASAP" ? "rush" : ""} ${glow(job.id)} ${linkedJobs.includes(job.id) ? "linked" : ""} ${
              jobDrag && jobDrag !== job.id && jobOver === job.id ? "drop" : ""
            } ${jobDrag === job.id ? "lifted" : ""}`}
            data-tip={
              planning
                ? "Click to see its stations, or drag it onto a job due the same day to go just before it."
                : "Click to see its stations."
            }
            draggable={planning}
            onDragStart={(event) => {
              event.dataTransfer.setData("text/plain", job.id);
              event.dataTransfer.effectAllowed = "move";
              setJobDrag(job.id);
            }}
            onDragEnd={() => {
              setJobDrag(null);
              setJobOver(null);
            }}
            onDragOver={(event) => {
              if (!jobDrag || jobDrag === job.id) return;
              event.preventDefault();
              setJobOver(job.id);
            }}
            onDrop={(event) => {
              event.preventDefault();
              const moving = jobDrag;
              setJobDrag(null);
              setJobOver(null);
              if (moving) dropJob(moving, job.id);
            }}
            onClick={(event) => {
              // A click on the row, not on one of its controls, shows where the job goes.
              if ((event.target as HTMLElement).closest("button")) return;
              for (const place of stationsOf(job.id)) floor.current?.ping(place);
            }}
          >
            <div className="line">
              <b>
                <span className="seq">{index + 1}</span>
                <Qty n={job.quantity} name={itemName(job.itemId)} />
              </b>
              <span className="id">{/job \d+$/.exec(job.id)?.[0].replace("job", "Job") ?? job.id}</span>
            </div>
            {placeBefore &&
              (() => {
                const was = placeBefore.get(job.id);
                if (was === index + 1) return null;
                return (
                  <p className={`moved ${was === undefined || was > index + 1 ? "up" : "down"}`}>
                    {was === undefined
                      ? "New: your last change made this job"
                      : `Your last change moved it from ${nth(was)} to ${nth(index + 1)}`}
                  </p>
                );
              })()}
            <div className="line">
              <span
                className="meta"
                data-tip={(() => {
                  if (!job.dueDate || job.deadlineType === "No Deadline") return undefined;
                  const order = orderFedBy(state, job);
                  return order
                    ? `Carbon wants it finished the week before ${order.customer}’s order ships on ${dayLabel(order.promisedDate)}.`
                    : "Carbon wants it finished the week before it is needed, so this date is earlier than the order’s.";
                })()}
              >
                {/* A job with no deadline keeps its date in Carbon, but the date decides nothing, so it is not shown. */}
                {job.deadlineType === "No Deadline"
                  ? DEADLINE_NAME[job.deadlineType]
                  : `${
                      !job.dueDate
                        ? "No due date"
                        : job.dueDate < today
                          ? `Overdue since ${dayLabel(job.dueDate).slice(4)}`
                          : job.dueDate === today
                            ? "Due today"
                            : `Due ${dayLabel(job.dueDate)}`
                    } · ${DEADLINE_NAME[job.deadlineType]}`}
              </span>
              {planning && (
                <button
                  className="act"
                  aria-expanded={jobOpen === job.id}
                  onClick={() => setJobOpen(jobOpen === job.id ? null : job.id)}
                >
                  {jobOpen === job.id ? "Done" : "Change"}
                </button>
              )}
            </div>
            {(() => {
              // How much work the job still holds, and the day the schedule has it done.
              const steps = schedule.operations.filter((op) => op.jobId === job.id && op.durationHours > 0);
              const placed = schedule.jobs.find((entry) => entry.jobId === job.id);
              if (steps.length === 0) return null;
              return (
                <dl className="pairs">
                  <dt>Work</dt>
                  <dd data-tip={`${steps.map((op) => `${op.name} ${duration(op.durationHours)}`).join(", ")}.`}>
                    <Hours value={steps.reduce((sum, op) => sum + op.durationHours, 0)} />
                    <span className="each">{count(steps.length, "step")}</span>
                  </dd>
                  <dt>Done</dt>
                  <dd
                    className={placed?.late ? "behind" : ""}
                    data-tip="The day the schedule finishes its last step, with this week's people and hours."
                  >
                    {placed?.projectedFinishDay ? dayLabel(placed.projectedFinishDay) : "Not placed yet"}
                    {placed?.late && <span className="each">after its due day</span>}
                  </dd>
                </dl>
              );
            })()}
            {planning && jobOpen === job.id && (
              <div className="pick" role="radiogroup" aria-label={`Deadline type of ${job.id}`}>
                {DEADLINE_TYPES.map((type) => (
                  <button
                    key={type}
                    role="radio"
                    aria-checked={job.deadlineType === type}
                    className={job.deadlineType === type ? "on" : ""}
                    data-tip={DEADLINE_MEANS[type]}
                    onClick={() => {
                      if (job.deadlineType !== type) play({ type: "deadline", jobId: job.id, deadlineType: type });
                    }}
                  >
                    {DEADLINE_SHORT[type]}
                    {type === "ASAP" && job.deadlineType !== "ASAP" && <small>{money(RUSH_FEE)}</small>}
                  </button>
                ))}
              </div>
            )}
            {planning &&
              jobOpen === job.id &&
              (() => {
                // Priority is offered only where Carbon would look at it: level on deadline type and due date.
                const level = state.scenario.jobs.find(
                  (other) =>
                    other.id !== job.id && other.deadlineType === job.deadlineType && other.dueDate === job.dueDate
                );
                if (!level) return null;
                return (
                  <div className="prio" data-tip={`Level with ${level.id}: the lower number goes first.`}>
                    <span>
                      Priority{" "}
                      <i className="info" aria-hidden="true">
                        i
                      </i>
                    </span>
                    <button
                      aria-label={`Priority ${job.priority - 1}: go earlier`}
                      disabled={job.priority <= 1}
                      onClick={() => play({ type: "priority", jobId: job.id, priority: job.priority - 1 })}
                    >
                      −
                    </button>
                    <b className="num">{job.priority}</b>
                    <button
                      aria-label={`Priority ${job.priority + 1}: go later`}
                      disabled={job.priority >= MAX_PRIORITY}
                      onClick={() => play({ type: "priority", jobId: job.id, priority: job.priority + 1 })}
                    >
                      +
                    </button>
                  </div>
                );
              })()}
            <p className="rule">
              {(() => {
                const rule = schedule.jobs.find((entry) => entry.jobId === job.id)?.decidedBy;
                const before = queue[index - 1];
                if (!rule || !before) return "First in line at every station it needs.";
                return `Behind ${before}: ${QUEUE_RULE[rule] ?? "it was started later"}.`;
              })()}
            </p>
          </article>
        );
      })}
    </>
  );
}
