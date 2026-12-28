// SPDX-License-Identifier: AGPL-3.0-only
// Carbon (github.com/crbnos/carbon). Modified or adapted versions of this file,
// including ports, remain AGPLv3; serving them over a network requires releasing their source.

import { parseDate } from "@internationalized/date";
import { applyWorkCenterSelections } from "@carbon/planning/scheduling/apply-work-center-selections.ts";
import type { CalendarWindow } from "@carbon/planning/scheduling/calendar-utils.ts";
import { buildScheduledOperations } from "@carbon/planning/scheduling/date-calculator.ts";
import { businessDayFromMs, DAY_MS } from "@carbon/planning/scheduling/date-utils.ts";
import {
  buildOperationDependencies,
  DependencyGraphImpl
} from "@carbon/planning/scheduling/dependency-manager.ts";
import { remainingWorkHours } from "@carbon/planning/scheduling/duration-calculator.ts";
import { type JobOrderRule, jobOrder } from "./job-order.ts";
import {
  closeHolidays,
  resolveLocationWindows,
  resolveWorkCenterWindows
} from "@carbon/planning/scheduling/machine-availability.ts";
import {
  calendarAdapters,
  computeNeedByDates
} from "@carbon/planning/scheduling/need-by-calculator.ts";
import {
  buildAbsencesByEmployee,
  buildAssignmentsByEmployee,
  buildOvertimeByEmployee,
  buildPeopleBudgets,
  buildPeopleByWorkCenter,
  extendWindowsByOvertime,
  type PeopleAssignmentRow,
  subtractAbsences,
  subtractDates,
  withHolidays
} from "@carbon/planning/scheduling/people-utils.ts";
import {
  calculatePrioritiesByWorkCenter,
  committedDueDate,
  toOperationWithJobInfo
} from "@carbon/planning/scheduling/priority-calculator.ts";
import type { ReservationInterval } from "@carbon/planning/scheduling/slot-allocator.ts";
import type {
  BaseOperation,
  JobOperationDependency,
  ScheduledOperation
} from "@carbon/planning/scheduling/types.ts";
import {
  type FiniteSchedulingContext,
  type PoolEmployee,
  projectedFinishMs,
  WorkCenterSelector,
  workCenterPools
} from "@carbon/planning/scheduling/work-center-selector.ts";
import {
  SCENARIO_LOCATION,
  type Scenario,
  type ScenarioJob
} from "./scenario.ts";

// The engine's own horizon (`SCHEDULING_HORIZON_DAYS`), restated because its
// file also loads the database provider.
const HORIZON_DAYS = 365;

export type ScheduledOperationView = {
  id: string;
  jobId: string;
  name: string;
  processId: string;
  /** Null when the operation found no work center. */
  workCenterId: string | null;
  /** Epoch milliseconds; null when it could not be placed. */
  start: number | null;
  end: number | null;
  /** Setup plus the longer of labor and machine time, for the job quantity. */
  durationHours: number;
  /** Its place in its work center's queue: 1 runs first. */
  dispatchPriority: number | null;
  /** The backward target: the day it must finish for the job to be on time. */
  needBy: string | null;
  hasConflict: boolean;
  conflictReason: string | null;
  /** Why it starts when it does; null when it started as early as it could. */
  scheduleNote: string | null;
  /** The people booked on it, by id; empty when it runs with nobody named. */
  operators: string[];
};

export type ScheduledJobView = {
  jobId: string;
  /** Its turn in the run: 0 claims capacity first. */
  sequence: number;
  /** The column that put it behind the job before it; null for the first. */
  decidedBy: JobOrderRule | null;
  /** The promised day, or null for an ASAP or No Deadline job. */
  committedDueDate: string | null;
  /** Epoch milliseconds of its last operation's end; null with no operations. */
  projectedFinish: number | null;
  /** The plant day it finishes on. */
  projectedFinishDay: string | null;
  late: boolean;
};

export type ScheduleResult = {
  /** Epoch milliseconds of the first instant of the scenario's today. */
  now: number;
  jobs: ScheduledJobView[];
  operations: ScheduledOperationView[];
  /** The hours each work center is open, from now to a week past the last end. */
  openHours: Record<string, CalendarWindow[]>;
  /** The end of `openHours`. */
  displayEnd: number;
};

/** Units of a step already made; a missing, negative or unreadable count is none. */
function unitsDone(job: ScenarioJob, stepId: string): number {
  const done = Number(job.quantityComplete?.[stepId]);
  return Number.isFinite(done) && done > 0 ? done : 0;
}

// A finished operation is left out, as the product's own load leaves out an
// operation that is Done: the one after it then waits for nothing.
function operationsOf(job: ScenarioJob, scenario: Scenario): BaseOperation[] {
  const item = scenario.items.find((candidate) => candidate.id === job.itemId);
  const operationQuantity = job.quantity + (Number(job.scrapQuantity) || 0);
  return (item?.routing ?? [])
    .map((step, index) => {
      const quantityComplete = unitsDone(job, step.id);
      return {
        id: `${job.id}:${step.id}`,
        jobId: job.id,
        jobMakeMethodId: job.id,
        description: step.name,
        deadlineType: job.deadlineType,
        processId: step.processId,
        workCenterId: null,
        operationOrder: step.order,
        operationType: "Process" as const,
        operationQuantity,
        quantityComplete,
        setupTime: step.setupTime,
        setupUnit: step.setupUnit,
        laborTime: step.laborTime,
        laborUnit: step.laborUnit,
        machineTime: step.machineTime,
        machineUnit: step.machineUnit,
        status:
          quantityComplete > 0 ? ("In Progress" as const) : ("Ready" as const),
        order: index + 1
      };
    })
    .filter(
      (operation) =>
        operation.quantityComplete < Math.max(operation.operationQuantity, 1)
    );
}

const abilityOf = (processId: string) => `ability:${processId}`;

/**
 * The people inputs of a run, built from the scenario's board as
 * `buildFiniteContext` builds them from the database: each person's hours less
 * absences and holidays, plus overtime, and the board by work center and day.
 */
function peopleBoard(
  scenario: Scenario,
  range: {
    timeZone: string;
    now: number;
    rangeEnd: number;
    holidayDates: Set<string>;
    locationWindows: CalendarWindow[];
  }
) {
  const { timeZone, now, rangeEnd, holidayDates, locationWindows } = range;
  const people = scenario.people ?? [];
  const known = new Set(people.map((person) => person.id));
  const stations = new Set(scenario.workCenters.map((center) => center.id));
  const rows: PeopleAssignmentRow[] = (scenario.assignments ?? [])
    .filter((row) => known.has(row.personId) && stations.has(row.workCenterId))
    .map((row) => ({
      workCenterId: row.workCenterId,
      employeeId: row.personId,
      date: row.date,
      shiftId: null,
      hours: row.hours ?? null,
      overtimeHours: row.overtimeHours ?? 0
    }));
  const employeeIds = people.map((person) => person.id);
  const absences = buildAbsencesByEmployee(
    (scenario.absences ?? []).map((absence) => ({
      employeeId: absence.personId,
      date: absence.date,
      shiftId: null
    }))
  );
  const absentByEmployee = withHolidays(absences, employeeIds, holidayDates);
  const present = rows.filter(
    (row) => !absentByEmployee.get(row.employeeId)?.has(row.date)
  );
  const overtime = buildOvertimeByEmployee(present);

  const windowsByEmployee = new Map<string, CalendarWindow[]>();
  for (const person of people) {
    const own =
      person.shifts.length === 0
        ? locationWindows
        : subtractDates(
            resolveLocationWindows({
              timezone: timeZone,
              locationShiftRows: person.shifts.map((shift) => ({
                ...shift,
                timezone: timeZone
              })),
              rangeStart: now,
              rangeEnd
            }),
            holidayDates,
            timeZone
          );
    const there = subtractAbsences(
      own,
      absences.get(person.id) ?? new Set(),
      timeZone
    );
    const extra = overtime.get(person.id);
    windowsByEmployee.set(
      person.id,
      extra ? extendWindowsByOvertime(there, extra, timeZone) : there
    );
  }

  const employeesByAbility = new Map<string, PoolEmployee[]>();
  for (const person of people) {
    for (const processId of person.abilities) {
      const list = employeesByAbility.get(abilityOf(processId)) ?? [];
      list.push({
        employeeId: person.id,
        expiresAt: null,
        windows: windowsByEmployee.get(person.id) ?? []
      });
      employeesByAbility.set(abilityOf(processId), list);
    }
  }

  const peopleByWorkCenter = buildPeopleByWorkCenter(present);
  return {
    windowsByEmployee,
    employeesByAbility,
    peopleByWorkCenter,
    assignmentsByEmployee: buildAssignmentsByEmployee(peopleByWorkCenter),
    peopleBudgets: buildPeopleBudgets(present),
    reservationsByEmployee: new Map<string, ReservationInterval[]>(),
    requirementByProcess: new Map(
      scenario.processes
        .filter((process) => process.requiresAbility)
        .map((process) => [
          process.id,
          { abilityId: abilityOf(process.id), abilityName: process.name }
        ])
    )
  };
}

/**
 * Schedules a scenario's jobs with Carbon's finite placement, as a location
 * run does: jobs in `jobOrder`, each placed forward from now on work centers
 * that run one operation at a time, a later job seeing every earlier job's
 * reservations. Nothing is stored.
 *
 * People work as on the Resource Planning board: the people assigned to a
 * work center on a day work its operation together and share the labor, and
 * with `requiresStaffing` a work center nobody is assigned to runs nothing.
 *
 * The simulator leaves out operation batches, outside processing, maintenance
 * downtime and abilities that expire.
 */
export function scheduleScenario(scenario: Scenario): ScheduleResult {
  const timeZone = scenario.timeZone || "UTC";
  const now = parseDate(scenario.today).toDate(timeZone).getTime();
  const rangeEnd = now + (HORIZON_DAYS + 7) * DAY_MS;
  const holidayDates = new Set(scenario.holidays);

  const workCenters = scenario.workCenters.map((workCenter) => ({
    id: workCenter.id,
    alwaysOn: workCenter.alwaysOn,
    locationId: SCENARIO_LOCATION,
    timezone: timeZone
  }));
  const calendars = closeHolidays({
    windowsByWorkCenter: resolveWorkCenterWindows({
      workCenters,
      workCenterShiftRows: scenario.workCenters.flatMap((workCenter) =>
        workCenter.shifts.map((shift) => ({
          ...shift,
          workCenterId: workCenter.id,
          timezone: timeZone
        }))
      ),
      locationShiftRows: [],
      rangeStart: now,
      rangeEnd
    }),
    workCenters,
    holidayDates
  });
  const locationWindows = subtractDates(
    resolveLocationWindows({
      timezone: timeZone,
      locationShiftRows: [],
      rangeStart: now,
      rangeEnd
    }),
    holidayDates,
    timeZone
  );
  const { calendarHoursPerDay, workingDayTest } = calendarAdapters(
    { workCenterCalendars: calendars, locationDefaultWindows: locationWindows },
    timeZone
  );
  const people = peopleBoard(scenario, {
    timeZone,
    now,
    rangeEnd,
    holidayDates,
    locationWindows
  });
  const pools = workCenterPools(
    scenario.processes.map((process) => ({
      id: process.id,
      name: process.name,
      workCenters: process.workCenterIds
    })),
    workCenters
  );

  // A job's place in the list is its age: the run reads `createdAt`.
  const rows = scenario.jobs.map((job, index) => ({
    job,
    row: {
      ...job,
      createdAt: parseDate("2000-01-01").add({ days: index }).toString()
    }
  }));
  rows.sort((a, b) => jobOrder(a.row, b.row).order);

  const reservations = new Map<string, ReservationInterval[]>();
  const jobs: ScheduledJobView[] = [];
  const placed: {
    job: ScenarioJob;
    operation: ScheduledOperation;
    view: Omit<ScheduledOperationView, "dispatchPriority">;
  }[] = [];

  rows.forEach(({ job, row }, sequence) => {
    const operations = operationsOf(job, scenario);
    const scheduled = buildScheduledOperations(operations);
    const dependencies: JobOperationDependency[] = [];
    for (const [operationId, dependsOn] of buildOperationDependencies(
      operations
    )) {
      for (const dependsOnId of dependsOn) {
        dependencies.push({ operationId, dependsOnId, jobId: job.id });
      }
    }
    const dueDate = committedDueDate(job);

    const needBy = computeNeedByDates({
      operations: [...scheduled.values()],
      graph: new DependencyGraphImpl(
        operations.map((operation) => ({
          id: operation.id,
          jobId: operation.jobId,
          processId: operation.processId
        })),
        dependencies
      ),
      jobDueDate: dueDate,
      calendarHoursPerDay,
      workingDayTest
    });

    const context: FiniteSchedulingContext = {
      capacityByWorkCenter: new Map(
        workCenters.map((workCenter) => [
          workCenter.id,
          {
            workCenter: { id: workCenter.id, alwaysOn: workCenter.alwaysOn },
            windows: calendars.get(workCenter.id) ?? [],
            // the selector adds this job's own placements to the list
            reservations: [...(reservations.get(workCenter.id) ?? [])]
          }
        ])
      ),
      requirementByProcess: people.requirementByProcess,
      employeesByAbility: people.employeesByAbility,
      // one map for the run: a person booked by an earlier job stays booked
      reservationsByEmployee: people.reservationsByEmployee,
      dependencies,
      now,
      horizonDays: HORIZON_DAYS,
      windowsEnd: rangeEnd,
      peopleByWorkCenter: people.peopleByWorkCenter,
      assignmentsByEmployee: people.assignmentsByEmployee,
      requiresStaffing: scenario.requiresStaffing ?? false,
      peopleBudgets: people.peopleBudgets,
      windowsByEmployee: people.windowsByEmployee,
      locationWindows,
      clockedInByOperation: new Map(),
      timeZone,
      // Setup is paid once: a started operation books only the work left.
      operationsWithEvents: new Set(
        operations.flatMap((operation) =>
          operation.id && (operation.quantityComplete ?? 0) > 0
            ? [operation.id]
            : []
        )
      )
    };
    const selector = new WorkCenterSelector(pools);
    selector.setFiniteContext(context);
    const selections = selector.selectWorkCentersForOperations(
      [...scheduled.values()],
      { jobDueDate: dueDate }
    );
    const applied = applyWorkCenterSelections(scheduled, selections, timeZone);
    const planned = selector.getPlannedReservations();

    const reservationByOperation = new Map(
      planned
        .filter((reservation) => reservation.resourceKind === "WorkCenter")
        .map((reservation) => [reservation.operationId, reservation])
    );
    for (const reservation of planned) {
      if (
        reservation.resourceKind !== "WorkCenter" ||
        reservation.isPlaceholder ||
        reservation.endAt <= reservation.startAt
      ) {
        continue;
      }
      const list = reservations.get(reservation.resourceId) ?? [];
      list.push({
        startAt: reservation.startAt,
        endAt: reservation.endAt,
        readableJobId: job.id
      });
      reservations.set(reservation.resourceId, list);
    }

    for (const operation of applied.values()) {
      const reservation = reservationByOperation.get(operation.id);
      const isPlaced = Boolean(reservation && !reservation.isPlaceholder);
      placed.push({
        job,
        operation,
        view: {
          id: operation.id,
          jobId: job.id,
          name: operation.description ?? operation.id,
          processId: operation.processId ?? "",
          workCenterId: isPlaced ? (operation.workCenterId ?? null) : null,
          start: isPlaced ? reservation!.startAt : null,
          end: isPlaced ? reservation!.endAt : null,
          // What is left to book, by the rule the placement itself uses.
          durationHours: remainingWorkHours(
            operation,
            context.operationsWithEvents.has(operation.id)
          ).durationHours,
          needBy: needBy.get(operation.id) ?? null,
          hasConflict: operation.hasConflict,
          conflictReason: operation.conflictReason,
          scheduleNote: reservation?.scheduleNote ?? null,
          operators: isPlaced
            ? [
                ...new Set(
                  planned
                    .filter(
                      (booking) =>
                        booking.resourceKind === "Employee" &&
                        booking.operationId === operation.id
                    )
                    .map((booking) => booking.resourceId)
                )
              ].sort()
            : []
        }
      });
    }

    const finish = projectedFinishMs(selections.values(), planned);
    const finishDay =
      finish === null ? null : businessDayFromMs(finish, timeZone);
    const previous = rows[sequence - 1];
    jobs.push({
      jobId: job.id,
      sequence,
      decidedBy: previous ? jobOrder(previous.row, row).rule : null,
      committedDueDate: dueDate,
      projectedFinish: finish,
      projectedFinishDay: finishDay,
      late: Boolean(dueDate && finishDay && finishDay > dueDate)
    });
  });

  const priorities = calculatePrioritiesByWorkCenter(
    placed
      .filter(({ view }) => view.workCenterId !== null)
      .map(({ job, operation }) =>
        toOperationWithJobInfo(operation, job.priority, job.deadlineType)
      )
  );

  const lastEnd = Math.max(
    now,
    ...jobs.map((job) => job.projectedFinish ?? now)
  );
  const displayEnd = Math.min(rangeEnd, lastEnd + 7 * DAY_MS);
  const openHours: Record<string, CalendarWindow[]> = {};
  for (const [workCenterId, windows] of calendars) {
    openHours[workCenterId] = windows
      .filter((window) => window.start < displayEnd)
      .map((window) => ({
        start: window.start,
        end: Math.min(window.end, displayEnd)
      }));
  }

  return {
    now,
    jobs,
    operations: placed.map(({ view }) => ({
      ...view,
      dispatchPriority: priorities.get(view.id) ?? null
    })),
    openHours,
    displayEnd
  };
}
