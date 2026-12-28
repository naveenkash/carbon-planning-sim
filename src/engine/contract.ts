// SPDX-License-Identifier: AGPL-3.0-only
// Proves that api.d.ts, the view the game is compiled against, says the same as the engine's source.
// `pnpm typecheck:engine` compiles this file; a 'never' in an error names the type that changed.
import type * as Game from "./api.d.ts";
import type * as Engine from "./index.ts";

// Mutually assignable, wrapped so a union is compared whole.
type Same<A, B> = [A] extends [B] ? ([B] extends [A] ? true : never) : never;

export const checks: [
  Same<Engine.Scenario, Game.Scenario>,
  Same<Engine.ScenarioItem, Game.ScenarioItem>,
  Same<Engine.ScenarioJob, Game.ScenarioJob>,
  Same<Engine.ScenarioPolicy, Game.ScenarioPolicy>,
  Same<Engine.ScenarioRoutingStep, Game.ScenarioRoutingStep>,
  Same<Engine.ScenarioWorkCenter, Game.ScenarioWorkCenter>,
  Same<Engine.ScenarioProcess, Game.ScenarioProcess>,
  Same<Engine.ScenarioPerson, Game.ScenarioPerson>,
  Same<Engine.ScenarioAssignment, Game.ScenarioAssignment>,
  Same<Engine.PlanResult, Game.PlanResult>,
  Same<Engine.PlannedOrderView, Game.PlannedOrderView>,
  Same<Engine.ChangeMessage, Game.ChangeMessage>,
  Same<Engine.ScheduleResult, Game.ScheduleResult>,
  Same<Engine.ScheduledJobView, Game.ScheduledJobView>,
  Same<Engine.ScheduledOperationView, Game.ScheduledOperationView>,
  Same<Engine.JobOrderRule, Game.JobOrderRule>,
  Same<Engine.CalendarWindow, Game.CalendarWindow>,
  Same<typeof Engine.MANUAL_POLICY, typeof Game.MANUAL_POLICY>,
  Same<typeof Engine.scenarioItem, typeof Game.scenarioItem>,
  Same<typeof Engine.emptyScenario, typeof Game.emptyScenario>,
  Same<typeof Engine.planScenario, typeof Game.planScenario>,
  Same<typeof Engine.scheduleScenario, typeof Game.scheduleScenario>,
  Same<typeof Engine.releasePlannedOrder, typeof Game.releasePlannedOrder>,
  Same<typeof Engine.plantTime, typeof Game.plantTime>,
  Same<typeof Engine.plantDays, typeof Game.plantDays>
] = [
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true,
  true
];
