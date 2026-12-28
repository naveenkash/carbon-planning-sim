// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it } from "vitest";
import { busyShop } from "./busy-shop.ts";
import { addDays, dayLabel } from "./dates.ts";
import { OVERTIME_FEE, RUSH_FEE, TRAINING_FEE } from "./economy.ts";
import { explainMove, orderFedBy, stationCapacity, whyOrdered } from "./explain.ts";
import { advanceWeek, applyMove, currentPlan, newGame, releaseAllDue } from "./game.ts";
import type { GameState, Move } from "./types.ts";
import { STATIONS } from "./world.ts";

const told = (state: GameState, move: Move) => {
  const after = applyMove(state, move).state;
  return { after, said: explainMove(state, after, move) };
};
const planned = (state: GameState, type: "Make" | "Buy") =>
  currentPlan(state)
    .items.flatMap((item) => item.plannedOrders)
    .find((order) => order.type === type)!;
const text = (said: { effects: { label: string; text: string }[] }, label: string) =>
  said.effects.find((effect) => effect.label === label)?.text;
/** A changed value as the panel shows it: what it was, then what it is. */
const change = (said: { effects: { label: string; text: string; was?: string }[] }, label: string) => {
  const effect = said.effects.find((found) => found.label === label);
  return effect ? `${effect.was} → ${effect.text}` : undefined;
};

describe("explainMove", () => {
  it("a released Make names the new job, its place in the queue and its first station", () => {
    const state = newGame(7);
    // A ticket to do this week: only those are counted as left.
    const due = currentPlan(state)
      .items.flatMap((item) => item.plannedOrders)
      .filter((order) => order.type === "Make")
      .sort((x, y) => x.releaseDate.localeCompare(y.releaseDate))[0]!;
    const { after, said } = told(state, { type: "release", plannedOrderId: due.id });
    const job = after.scenario.jobs.at(-1)!;
    expect(said.verb).toBe("Started");
    // The demand that made MRP suggest it is told with the move, so cause and effect sit together.
    expect(said.because).toMatch(
      /You have .+ on the shelf and .+ being made, (so you are \d+ short|which leaves too few spare)|keeps enough on the shelf/
    );
    expect(said.touched).toEqual([job.id]);
    expect(STATIONS as readonly string[]).toContain(said.where);
    expect(text(said, "Place in line")).toContain(`of ${after.scenario.jobs.length} job`);
    // Starting a job can add a ticket for its parts, so the count moves only when the week's total did.
    const dueThisWeek = (at: GameState) =>
      currentPlan(at)
        .items.flatMap((item) => item.plannedOrders)
        .filter((order) => order.releaseDate <= addDays(at.scenario.today, 6)).length;
    const left = said.effects.find((effect) => effect.label === "Tickets left this week");
    if (dueThisWeek(after) === dueThisWeek(state)) expect(left).toBeUndefined();
    else {
      expect(left!.text).toMatch(/^\d+ tickets?$/);
      // The count before the move is kept apart, so the panel can show both.
      expect(Number.parseInt(left!.text, 10)).toBe(dueThisWeek(after));
      expect(Number(left!.was)).toBe(dueThisWeek(state));
    }
    // The verdict on the due date is what a player reads first.
    expect(said.effects[0]!.label).toBe("Due date");
  });

  it("a part finished after its own date states the date and warns of nothing", () => {
    // No customer waits on a part's date, so nothing is missed: the card says the date and the finish time.
    let seen = 0;
    for (const seed of [3, 7, 11]) {
      let state = newGame(seed);
      for (let week = 0; week < 6 && state.phase === "planning"; week++) {
        for (const order of currentPlan(state).items.flatMap((item) => item.plannedOrders)) {
          if (order.type !== "Make") continue;
          const { after, said } = told(state, { type: "release", plannedOrderId: order.id });
          const job = after.scenario.jobs.find((made) => !state.scenario.jobs.some((old) => old.id === made.id));
          const due = said.effects.find((effect) => effect.label === "Due date" && effect.tone === "plain");
          if (!job || !due) continue;
          seen++;
          expect(orderFedBy(after, job)).toBeUndefined();
          expect(due.text).toBe(dayLabel(job.dueDate!));
          expect(said.effects.some((effect) => /miss/i.test(effect.text))).toBe(false);
        }
        state = advanceWeek(releaseAllDue(state));
      }
    }
    expect(seen).toBeGreaterThan(0);
  });

  it("a job past its own date is a warning only when its order would ship late", () => {
    // Over a few runs: every job started after its own date either still ships in time and says so, or does not.
    let seen = 0;
    for (const seed of [3, 7, 11]) {
      let state = newGame(seed);
      for (let week = 0; week < 6 && state.phase === "planning"; week++) {
        for (const order of currentPlan(state).items.flatMap((item) => item.plannedOrders)) {
          if (order.type !== "Make") continue;
          const { after, said } = told(state, { type: "release", plannedOrderId: order.id });
          const job = after.scenario.jobs.find((made) => !state.scenario.jobs.some((old) => old.id === made.id));
          const ready = said.effects.find((effect) => effect.label === "Ready" && /order/.test(effect.text));
          if (!job || !ready) continue;
          seen++;
          const fed = orderFedBy(after, job)!;
          expect(fed.promisedDate > job.dueDate!).toBe(true);
          expect(ready.tone).toBe(/before the order ships|the day the order ships/.test(ready.text) ? "good" : "bad");
          expect(said.effects.some((effect) => /Will miss/.test(effect.text))).toBe(false);
        }
        state = advanceWeek(releaseAllDue(state));
      }
    }
    expect(seen).toBeGreaterThan(0);
  });

  it("a started job says when it starts and finishes, on the shop's clock", () => {
    const state = newGame(7);
    const due = currentPlan(state)
      .items.flatMap((item) => item.plannedOrders)
      .filter((order) => order.type === "Make")
      .sort((x, y) => x.releaseDate.localeCompare(y.releaseDate))[0]!;
    const { said } = told(state, { type: "release", plannedOrderId: due.id });
    const [starts, finishes] = [text(said, "Starts")!, text(said, "Finishes")!];
    // Nobody is in before 08:00, and the last step ends on a working day, not at midnight.
    expect(starts).toMatch(/^(Mon|Tue|Wed|Thu|Fri) \d+ \w{3} (0[89]|1[0-5]):\d\d$/);
    expect(finishes).toMatch(/^\w{3} \d+ \w{3} (0[89]|1[0-6]):\d\d$/);
    expect(starts).not.toBe(finishes);
  });

  it("a released Buy lands on the dock and says what the truck will cost", () => {
    const state = busyShop(7);
    const { after, said } = told(state, { type: "release", plannedOrderId: planned(state, "Buy").id });
    expect(said.verb).toBe("Ordered");
    expect(said.where).toBe("dock");
    expect(said.touched).toEqual([after.scenario.purchaseOrders.at(-1)!.id]);
    expect(text(said, "Cost")).toMatch(/^−\$[\d,]+ when the truck lands$/);
  });

  it("a Buy that lands after it is needed is told as bad, with the days it is short", () => {
    let found = false;
    for (let seed = 1; seed <= 30 && !found; seed++) {
      let state = newGame(seed);
      for (let week = 0; week < 3 && !found && state.phase === "planning"; week++) {
        for (const order of currentPlan(state).items.flatMap((item) => item.plannedOrders)) {
          if (order.type !== "Buy") continue;
          const { said } = told(state, { type: "release", plannedOrderId: order.id });
          const arrives = said.effects.find((effect) => effect.label === "Arrives")!;
          if (arrives.tone === "bad") {
            expect(arrives.text).toMatch(/\d+ days? after it is needed$/);
            expect(said.lesson).toContain("time to deliver");
            found = true;
            break;
          }
        }
        state = advanceWeek(state);
      }
    }
    expect(found).toBe(true);
  });

  it("never gives the day another job finishes, only sooner or later", () => {
    let state = busyShop(7);
    for (let i = 0; i < 3; i++) {
      const order = planned(state, "Make");
      const next = told(state, { type: "release", plannedOrderId: order.id });
      for (const effect of next.said.effects) {
        // The job just started shows its own clock; what it did to the others is still only sooner or later.
        if (["Due date", "Starts", "Finishes", "Ready"].includes(effect.label)) continue;
        expect(effect.text).not.toMatch(/(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d/);
      }
      state = next.after;
    }
  });

  it("a rush tells its fee, and undoing it gives the fee back", () => {
    let state = newGame(7);
    state = told(state, { type: "release", plannedOrderId: planned(state, "Make").id }).after;
    const jobId = state.scenario.jobs.find((job) => job.deadlineType !== "ASAP")!.id;
    const on = told(state, { type: "rush", jobId });
    expect(on.said.verb).toBe("Rushed");
    expect(change(on.said, "Extra costs this week")).toBe(`$0 → −$${RUSH_FEE}`);
    const off = told(on.after, { type: "rush", jobId });
    expect(off.said.verb).toBe("Rush undone");
    expect(change(off.said, "Extra costs this week")).toBe(`−$${RUSH_FEE} → $0`);
  });

  it("overtime tells the station's hours before and after, and removing it tells them back", () => {
    const state = newGame(7);
    const on = told(state, { type: "overtime", stationId: "welder", shift: "saturday" });
    expect(change(on.said, "Open hours")).toBe("40 → 48 this week");
    expect(change(on.said, "Extra costs this week")).toBe(`$0 → −$${OVERTIME_FEE.saturday}`);
    expect(on.said.where).toBe("welder");
    const off = told(on.after, { type: "overtime", stationId: "welder", shift: null });
    expect(change(off.said, "Open hours")).toBe("48 → 40 this week");
    expect(off.said.verb).toBe("Extra hours removed");
  });

  it("overtime where no work waits says that no job finishes sooner", () => {
    const state = { ...newGame(7) };
    const empty = { ...state, scenario: { ...state.scenario, jobs: [] } };
    const { said } = told(empty, { type: "overtime", stationId: "paint", shift: "evening" });
    expect(text(said, "Jobs")).toBe("None finishes a day sooner");
  });

  it("a declined order tells the goodwill and the sales it cost", () => {
    const state = newGame(7);
    const orderId = state.newOrderIds[0]!;
    const { after, said } = told(state, { type: "decline", orderId });
    expect(change(said, "Goodwill")).toBe(`${state.goodwill} → ${after.goodwill}`);
    expect(text(said, "Sales given up")).toMatch(/^\$[\d,]+ of sales$/);
    expect(said.touched).toEqual([orderId]);
  });
});

describe("whyOrdered", () => {
  it("gives every ticket a reason drawn from demand the plan really holds", () => {
    for (const seed of [1, 7, 42]) {
      let state = newGame(seed);
      for (let week = 0; week < 3; week += 1) {
        for (const item of currentPlan(state).items) {
          for (const order of item.plannedOrders) {
            const why = whyOrdered(item, order);
            const demand = item.rows
              .slice(0, order.week + 1)
              .reduce((sum, row) => sum + row.orderDemand + row.dependentDemand + row.forecastDemand, 0);
            if (demand > 0)
              expect(why).toMatch(/^By then .+\. What you have and what is on the way do not cover that\.$/);
            else expect(why).toBe("It keeps enough on the shelf.");
          }
        }
        state = advanceWeek(state);
      }
    }
  });

  it("calls firm demand for a part released jobs, since no customer orders a part", () => {
    const rows = [{ orderDemand: 36, forecastDemand: 0, dependentDemand: 12 }];
    expect(whyOrdered({ itemId: "tube", rows }, { week: 0 })).toBe(
      "By then jobs you started need 36 as parts and jobs still to start need 12 as parts. What you have and what is on the way do not cover that."
    );
    expect(whyOrdered({ itemId: "city-bike", rows }, { week: 0 })).toContain("customers ordered 36");
  });

  it("says a bought part is needed by jobs, and never that customers ordered it", () => {
    const plan = currentPlan(busyShop(7));
    const bought = plan.items.filter((item) => item.plannedOrders.some((order) => order.type === "Buy"));
    expect(bought.length).toBeGreaterThan(0);
    for (const item of bought) {
      for (const order of item.plannedOrders) {
        const why = whyOrdered(item, order);
        expect(why).toContain("as parts");
        expect(why).not.toContain("customers");
      }
    }
  });

  it("shows its sum when it knows the shelf: needed, less what is here and coming", () => {
    const rows = [{ orderDemand: 12, forecastDemand: 0, dependentDemand: 0, openSupply: 0 }];
    expect(whyOrdered({ itemId: "city-bike", rows }, { week: 0 }, { onHand: 4, made: true })).toBe(
      "By then customers ordered 12. You have 4 on the shelf and none being made, so you are 8 short."
    );
    const coming = [{ orderDemand: 0, forecastDemand: 0, dependentDemand: 20, openSupply: 6 }];
    expect(
      whyOrdered(
        { itemId: "tube", rows: coming, plannedOrders: [{ week: -1, quantity: 4 }] },
        { week: 0 },
        { onHand: 0, made: false }
      )
    ).toBe(
      "By then jobs still to start need 20 as parts. You have none on the shelf and 6 on the way, so you are 14 short; earlier tickets cover 4 of that."
    );
    // Nothing short by the sum: the order keeps the spare stock up.
    expect(whyOrdered({ itemId: "tube", rows: coming }, { week: 0 }, { onHand: 30, made: false })).toContain(
      "too few spare"
    );
  });

  it("counts demand only up to the week the order is needed", () => {
    const rows = [
      { orderDemand: 2, forecastDemand: 0, dependentDemand: 0 },
      { orderDemand: 3, forecastDemand: 0, dependentDemand: 4 },
      { orderDemand: 50, forecastDemand: 9, dependentDemand: 0 }
    ];
    expect(whyOrdered({ rows }, { week: 1 })).toBe(
      "By then customers ordered 5 and jobs need 4 as parts. What you have and what is on the way do not cover that."
    );
    expect(whyOrdered({ rows }, { week: 0 })).toBe(
      "By then customers ordered 2. What you have and what is on the way do not cover that."
    );
    expect(whyOrdered({ rows: [] }, { week: 3 })).toBe("It keeps enough on the shelf.");
  });
});

describe("crew changes and capacity", () => {
  const busy = () => {
    let state = newGame(7);
    for (let i = 0; i < 12; i++) {
      const order = currentPlan(state).items.flatMap((item) => item.plannedOrders)[0];
      if (!order) break;
      state = applyMove(state, { type: "release", plannedOrderId: order.id }).state;
    }
    return state;
  };

  it("says which station gained a second pair of hands and which one stopped", () => {
    const { said } = told(busy(), { type: "assign", personId: "chen", day: "week", stationId: "welder" });
    expect(said.verb).toBe("Crew");
    expect(said.title).toBe("Chen works the Welder all week");
    expect(text(said, "Welder")).toBe("2 people all week");
    expect(text(said, "Paint Booth")).toBe("Nobody there. It makes nothing this week");
    expect(said.where).toBe("welder");
  });

  it("shows the hours a step takes with two people against one, and says setup is not shared", () => {
    const { said } = told(releaseAllDue(newGame(7)), {
      type: "assign",
      personId: "asha",
      day: "week",
      stationId: "bench"
    });
    expect(change(said, "Assemble 4 City Bikes")).toBe("14 hr → 7 hr with 2 people");
    expect(said.lesson).toContain("ends sooner");
    expect(said.lesson).toContain("Setup is not shared");
    expect(said.lesson).toContain("one job at a time");
  });

  it("says there is nothing to share when no job needs the station a second person joins", () => {
    const { said } = told(releaseAllDue(newGame(7)), {
      type: "assign",
      personId: "chen",
      day: "week",
      stationId: "welder"
    });
    expect(text(said, "Work to share")).toBe("No job needs the Welder then");
    expect(said.effects.some((effect) => effect.text.includes("with 2 people"))).toBe(false);
  });

  it("says a second person does not speed up the saw, where the machine sets the pace, and that a second machine would", () => {
    const { said } = told(busy(), { type: "assign", personId: "bruno", day: "week", stationId: "saw" });
    expect(text(said, "Speed")).toBe("The same. The machine sets the pace here");
    expect(said.effects.some((effect) => effect.text.includes("with 2 people"))).toBe(false);
    expect(said.lesson).toContain("A second machine would");
    expect(said.lesson).not.toContain("ends sooner");
  });

  it("says what a second machine needs and what it does, and warns while nobody is at it", () => {
    const { after, said } = told(busy(), { type: "machine", stationId: "saw" });
    expect(said.title).toBe("A second Saw is on the floor");
    expect(text(said, "Saw 2")).toBe("Nobody at it yet. It makes nothing");
    expect(change(said, "Extra costs this week")).toBe("$0 → −$200");
    expect(said.where).toBe("saw-2");
    const staffed = told(after, { type: "assign", personId: "bruno", day: "week", stationId: "saw-2" }).said;
    expect(staffed.title).toBe("Bruno works the Saw 2 all week");
    expect(change(staffed, "Saw 2")).toBe("0 → 40 hours with someone at it");
    const back = told(after, { type: "machine", stationId: null }).said;
    expect(back.title).toBe("The second Saw went back");
    expect(change(back, "Extra costs this week")).toBe("−$200 → $0");
  });

  it("shows the step getting longer again when the second person leaves", () => {
    const two = applyMove(releaseAllDue(newGame(7)), {
      type: "assign",
      personId: "asha",
      day: "week",
      stationId: "bench"
    }).state;
    const { said } = told(two, { type: "assign", personId: "asha", day: "week", stationId: "saw" });
    expect(change(said, "Assemble 4 City Bikes")).toBe("7 hr → 14 hr with 1 person");
    expect(said.lesson).not.toContain("ends sooner");
  });

  it("names the day for a one-day move and counts the hours the old station lost", () => {
    const { said } = told(busy(), { type: "assign", personId: "dara", day: 2, stationId: null });
    expect(said.title).toBe("Dara is off the floor on Wednesday");
    expect(change(said, "Assembly Bench")).toBe("40 → 32 hours with someone at it");
  });

  it("gives every station its crew, its hours and no more booked work than it has hours", () => {
    for (const state of [
      newGame(7),
      busy(),
      applyMove(busy(), { type: "assign", personId: "asha", day: "week", stationId: null }).state
    ]) {
      for (const row of stationCapacity(state)) {
        expect(row.crew).toHaveLength(6);
        expect(row.booked).toBeLessThanOrEqual(row.hours + 1e-6);
        expect(row.later).toBeGreaterThanOrEqual(0);
      }
    }
    const home = stationCapacity(newGame(7));
    expect(home.map((row) => row.hours)).toEqual([40, 40, 40, 40]);
    expect(home.find((row) => row.stationId === "saw")!.crew.slice(0, 5)).toEqual([
      ["Asha"],
      ["Asha"],
      ["Asha"],
      ["Asha"],
      ["Asha"]
    ]);
    expect(home.find((row) => row.stationId === "saw")!.crew[5]).toEqual([]);
  });

  it("splits a station's load by day: the days add up to the week, and no day holds more work than it has hours", () => {
    const two = applyMove(busy(), { type: "assign", personId: "asha", day: 1, stationId: "bench" }).state;
    const evening = applyMove(busy(), { type: "overtime", stationId: "welder", shift: "evening" }).state;
    const saturday = applyMove(busy(), { type: "overtime", stationId: "welder", shift: "saturday" }).state;
    for (const state of [newGame(7), busy(), two, evening, saturday]) {
      for (const row of stationCapacity(state)) {
        expect(row.days).toHaveLength(6);
        expect(row.days.reduce((sum, day) => sum + day.hours, 0)).toBeCloseTo(row.hours, 6);
        expect(row.days.reduce((sum, day) => sum + day.booked, 0)).toBeCloseTo(row.booked, 6);
        for (const day of row.days) expect(day.booked).toBeLessThanOrEqual(day.hours + 1e-6);
      }
    }
    const welder = (state: GameState) =>
      stationCapacity(state)
        .find((row) => row.stationId === "welder")!
        .days.map((day) => day.hours);
    expect(welder(busy())).toEqual([8, 8, 8, 8, 8, 0]);
    expect(welder(evening)).toEqual([14, 14, 14, 14, 14, 0]);
    expect(welder(saturday)).toEqual([8, 8, 8, 8, 8, 8]);
  });

  it("shows a day nobody is at the station as a day with no hours", () => {
    const off = applyMove(busy(), { type: "assign", personId: "asha", day: 2, stationId: null }).state;
    const saw = stationCapacity(off).find((row) => row.stationId === "saw")!;
    expect(saw.days.map((day) => day.hours)).toEqual([8, 8, 0, 8, 8, 0]);
    expect(saw.days[2]!.booked).toBe(0);
  });

  it("counts work at an empty station as waiting, not as booked", () => {
    const empty = applyMove(busy(), { type: "assign", personId: "dara", day: "week", stationId: null }).state;
    const bench = stationCapacity(empty).find((row) => row.stationId === "bench")!;
    const staffedBench = stationCapacity(busy()).find((row) => row.stationId === "bench")!;
    expect(bench.hours).toBe(0);
    expect(bench.booked).toBe(0);
    expect(bench.later).toBeGreaterThan(staffedBench.later);
  });
});

describe("training", () => {
  it("says who is learning what, when they are ready and what it costs", () => {
    const { after, said } = told(releaseAllDue(newGame(7)), { type: "train", personId: "chen", stationId: "bench" });
    expect(said.verb).toBe("Training");
    expect(said.title).toBe("Chen is learning the Assembly Bench");
    expect(text(said, "Ready")).toBe("Next week");
    expect(TRAINING_FEE).toBe(250);
    expect(change(said, "Extra costs this week")).toBe("$0 → −$250");
    expect(said.where).toBe("bench");
    expect(said.lesson).toContain("where the work is waiting");
    expect(said.lesson).toContain("abilities an employee has");
    // Training moves no job this week: nobody has changed station yet.
    expect(said.effects.map((effect) => effect.label)).toEqual(["Ready", "Extra costs this week"]);
    const second = told(after, { type: "train", personId: "asha", stationId: "welder" }).said;
    expect(change(second, "Extra costs this week")).toBe("−$250 → −$500");
  });

  it("after the training, moving the person to the new station is told as any crew move", () => {
    const trained = releaseAllDue(
      advanceWeek(applyMove(releaseAllDue(newGame(7)), { type: "train", personId: "chen", stationId: "bench" }).state)
    );
    const { said } = told(trained, { type: "assign", personId: "chen", day: "week", stationId: "bench" });
    expect(said.title).toBe("Chen works the Assembly Bench all week");
    expect(text(said, "Paint Booth")).toBe("Nobody there. It makes nothing this week");
  });
});

describe("a crew move from a station that keeps someone", () => {
  it("does not say the station they left stands still, and does when it is left empty", () => {
    const start = busyShop(7);
    const two = applyMove(start, { type: "assign", personId: "bruno", day: "week", stationId: "saw" }).state;
    const back = explainMove(
      two,
      applyMove(two, { type: "assign", personId: "bruno", day: "week", stationId: "welder" }).state,
      { type: "assign", personId: "bruno", day: "week", stationId: "welder" }
    );
    expect(back.lesson).toContain("still has someone");
    expect(back.lesson).not.toContain("stands still");
    const gone = explainMove(start, two, { type: "assign", personId: "bruno", day: "week", stationId: "saw" });
    expect(gone.lesson).not.toContain("still has someone");
  });
});
