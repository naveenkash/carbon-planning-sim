// SPDX-License-Identifier: AGPL-3.0-only
import { away } from "../common/away.ts";
import { useScreen } from "../screen/screen.tsx";
import { JobsTab } from "./JobsTab.tsx";
import { PeopleTab } from "./PeopleTab.tsx";
import { PlannerTab } from "./PlannerTab.tsx";
import { StockTab } from "./StockTab.tsx";
import { TicketsTab } from "./TicketsTab.tsx";

export function PlanRail() {
  const { dueNow, mode, panels, planTab, setPlanTab, shortOfCrew, state, stepTab } = useScreen();
  return (
    <aside className="rail right paper" {...away(mode !== "plan" || !panels)}>
      <div className="rail-head">
        <h1>Plan</h1>
        <div className="tabs" role="tablist" aria-label="Planning screens">
          {(
            [
              [
                "materials",
                "Tickets",
                dueNow.length,
                "What to make and buy this week. In Carbon: Planning, Material Planning."
              ],
              [
                "stock",
                "Stock",
                null,
                "What is on the shelf, what is on the way, and what is already promised. In Carbon: Inventory, and an item's bill of material and bill of process."
              ],
              [
                "jobs",
                "Jobs",
                state.scenario.jobs.length,
                "The jobs you started, and which one goes first. In Carbon: Scheduling, Priorities."
              ],
              [
                "people",
                "People",
                shortOfCrew.length > 0 ? String(shortOfCrew.length) : null,
                "Who works at which station each day. In Carbon: Planning, Resource Planning."
              ],
              ["planner", "Planner", null, "The week the planner suggests, change by change, before you apply it."]
            ] as const
          ).map(([id, label, count, tip]) => (
            <button
              key={id}
              role="tab"
              aria-selected={planTab === id}
              className={planTab === id ? "on" : ""}
              data-tip={tip}
              onClick={() => setPlanTab(id)}
            >
              {label}
              {count !== null && <b className={typeof count === "string" ? "alert" : ""}>{count}</b>}
              {stepTab === id && planTab !== id && <i className="changed" aria-label="Your last change shows here" />}
            </button>
          ))}
        </div>
      </div>
      <div className="rail-body" key={planTab}>
        {planTab === "materials" && <TicketsTab />}
        {planTab === "stock" && <StockTab />}
        {planTab === "people" && <PeopleTab />}
        {planTab === "jobs" && <JobsTab />}
        {planTab === "planner" && <PlannerTab />}
      </div>
    </aside>
  );
}
