// SPDX-License-Identifier: AGPL-3.0-only
// The first week, taught as tasks. Each step asks for one thing, lights the part
// of the screen it is about, and moves on when the player has done it.

export type CoachStep = {
  id: string;
  /** Which screen the step belongs to; it shows only there. */
  when: "plan" | "play" | "debrief";
  title: string;
  /** What to do, in plain words. A step about the tickets is given how many are still marked “Do it now”. */
  body: string | ((ticketsLeft: number) => string);
  /** Why it matters: the idea the step teaches. */
  why: string;
  /** A step the player does on the screen has no button; it ends when the game sees it done. */
  task: boolean;
};

export const COACH: CoachStep[] = [
  {
    id: "welcome",
    when: "plan",
    title: "You run a bike workshop for 8 weeks",
    body: "Each week you decide three things: what to make, what to buy, and who works where. Then the week runs and you see what your plan did.",
    why: "This is planning and scheduling as Carbon does it. The game uses Carbon’s own planner, so what you learn here is how the real app behaves.",
    task: false
  },
  {
    id: "orders",
    when: "plan",
    title: "Start with what customers want",
    body: "On the left are your customers’ orders. Each says how many bikes, the day it is due, and what it pays.",
    why: "Everything you make or buy starts from these. Ship by the due day for the full price; each late day costs 10%.",
    task: false
  },
  {
    id: "stock",
    when: "plan",
    title: "See what you have",
    body: "The floor now shows your warehouse, and the Stock page lists it: what is on the shelf, what is on the way, and what is already promised.",
    why: "You order only what the shelf and the open orders do not cover. Press “What it is made of” on a bike to see its parts and the stations it visits.",
    task: false
  },
  {
    id: "start-job",
    when: "plan",
    title: "Start a job",
    body: "On the right, find a MAKE ticket marked “Do it now” and press Start job.",
    why: "Carbon’s planner, called MRP, compared the orders with your stock and wrote these tickets. A ticket is only a suggestion: nothing is made until you start it.",
    task: true
  },
  {
    id: "read-change",
    when: "plan",
    title: "Read what that did",
    body: "This card tells you what your change did and why. Green helped, red hurt. On the floor, the cart that lit up is your new job, waiting at its first station.",
    why: "Every change you make is explained here, with the rule behind it. Undo takes it back, so trying things is safe.",
    task: false
  },
  {
    id: "order-parts",
    when: "plan",
    title: "Parts come later",
    body: "A job uses parts from the shelf. When a part will run short, a BUY ticket shows up here: press Order parts on it. In the first week the shelf has all it needs.",
    why: "A job cannot finish without its parts. A BUY ticket puts a truck on the way; it lands on the day shown under “Trucks on the way”.",
    task: false
  },
  {
    id: "jobs",
    when: "plan",
    title: "See the order your jobs run in",
    body: "Open the Jobs page at the top of the Plan panel.",
    why: "Every station takes jobs in this order: deadline type first, then the earliest due date. Each row says why it sits where it does, and you can change its deadline type.",
    task: true
  },
  {
    id: "people",
    when: "plan",
    title: "Check who works where",
    body: "Open the People page.",
    why: "A station makes nothing on a day with nobody at it. “Hours at each station” shows each station’s hours and how much work is waiting for them.",
    task: true
  },
  {
    id: "run",
    when: "plan",
    title: "Run the week",
    body: (ticketsLeft) =>
      ticketsLeft === 0
        ? "Nothing else needs doing this week. Press Run the week."
        : `${ticketsLeft === 1 ? "1 more ticket is" : `${ticketsLeft} more tickets are`} marked “Do it now”. Do ${ticketsLeft === 1 ? "it" : "them"} if you like, then press Run the week.`,
    why: "Carbon’s scheduler now places every job step on its station, hour by hour. A week that has run cannot be undone.",
    task: true
  },
  {
    id: "watch",
    when: "play",
    title: "Watch your plan play out",
    body: "The list on the left names each thing as it happens. Drag the timeline to go back, or press Skip to result.",
    why: "Each line is a consequence of a choice you made on Monday: a job you started, a truck you ordered, a station you staffed.",
    task: false
  },
  {
    id: "verdict",
    when: "debrief",
    title: "Read what decided the week",
    body: "The result names what went right or wrong, why, and what to try next week.",
    why: "Plan, run, read the result, plan better. That loop is the whole game. Each week brings new orders and sometimes a surprise.",
    task: false
  }
];

type Props = {
  at: number;
  /** Tickets still marked “Do it now”. */
  ticketsLeft: number;
  /** The step's task has been done and the next step is about to show. */
  done: boolean;
  onNext: () => void;
  onBack: (() => void) | null;
  onClose: () => void;
};

export function Coach({ at, ticketsLeft, done, onNext, onBack, onClose }: Props) {
  const step = COACH[at]!;
  const last = at === COACH.length - 1;
  return (
    <section className={`guide coach paper ${done ? "done" : ""}`} role="dialog" aria-label="How to play tour">
      <div className="coach-head">
        <span className="verb">
          How to play · step {at + 1} of {COACH.length}
        </span>
        <div className="coach-dots" aria-hidden="true">
          {COACH.map((entry, i) => (
            <i key={entry.id} className={i < at ? "past" : i === at ? "at" : ""} />
          ))}
        </div>
      </div>
      <h2 key={step.id}>{step.title}</h2>
      <p key={`do-${step.id}`} className="do">
        {step.task && <b>{done ? "Done" : "Your turn"}</b>}
        {typeof step.body === "string" ? step.body : step.body(ticketsLeft)}
      </p>
      <p key={`why-${step.id}`} className="because">
        <b>Why</b>
        {step.why}
      </p>
      <div className="actions">
        <button className="btn quiet" onClick={onClose} data-tip="Close the tour. “How to play” opens it again.">
          Skip the tour
        </button>
        {onBack && (
          <button className="btn quiet" onClick={onBack}>
            Back
          </button>
        )}
        {step.task ? (
          <span className="waiting">{done ? "Nice. Next step…" : "Waiting for you to do it"}</span>
        ) : (
          <button className="btn" onClick={last ? onClose : onNext}>
            {last ? "Finish the tour" : "Got it"}
          </button>
        )}
      </div>
    </section>
  );
}

/** Words a newcomer meets in the game, each in one sentence. */
export const WORDS: [string, string][] = [
  ["Customer order", "A promise to ship bikes by a due day. It pays when it ships."],
  [
    "MRP",
    "Material Requirements Planning: Carbon’s planner. It compares what customers want with what you have, and suggests what to make and buy, and when."
  ],
  [
    "Ticket",
    "One thing the planner suggests: MAKE a quantity of something, or BUY parts. It does nothing until you press its button."
  ],
  ["Release", "Carbon’s word for doing a ticket. A MAKE ticket becomes a job; a BUY ticket becomes a purchase order."],
  [
    "Stock (inventory)",
    "What is on the shelf now. “On the way” is already ordered or being made; “already promised” is what customers and started jobs will take."
  ],
  [
    "Bill of material",
    "The parts that go into one unit of something you make. A city bike is one frame and two wheels."
  ],
  [
    "Bill of process",
    "The stations a job visits, in order, and the hours each takes. A frame is cut, then welded, then painted."
  ],
  [
    "Job",
    "An order to make something in the workshop. It visits stations in turn: saw, welder, paint booth, assembly bench."
  ],
  ["Purchase order", "Parts ordered from a supplier. A truck brings them on its arrival day."],
  [
    "Lead time",
    "How long a supplier needs to deliver, or the workshop to make something. The planner counts back from the due day by this much to find the day to start."
  ],
  [
    "Queue",
    "The line of jobs waiting at a station. Deadline type decides who goes first, then the due date, then priority."
  ],
  [
    "Deadline type",
    "How firm a job’s due date is. Carbon takes ASAP jobs first, then hard deadlines, then soft deadlines, then jobs with no deadline."
  ],
  [
    "Priority",
    "A number on a job. Between jobs with the same deadline type and due date, the lower number goes first."
  ],
  [
    "Reorder rule",
    "How the planner decides when to order an item and how many: what is needed, a fixed amount, up to a maximum, or no tickets at all."
  ],
  ["Spare stock", "Carbon calls it safety stock: extra units kept on the shelf in case a truck is late."],
  [
    "Station",
    "A machine or bench where one step of a job is done. It works only when it is open and someone is assigned to it."
  ],
  [
    "Capacity",
    "The hours a station can work in the week. Work beyond those hours waits. Two people at one station finish hand work sooner; they do not add hours."
  ],
  [
    "Second machine",
    "One more machine for a station, in the spare bay. With a trained person at each, two jobs run at the same time. Carbon calls each machine a work center."
  ],
  ["Bottleneck", "The station with more work than hours. The whole shop ships only as fast as it works."],
  ["Overtime", "Extra open hours at one station for one week, for a fee: a Saturday, or evenings."],
  ["ASAP", "The deadline type that goes ahead of all others. It costs a fee, and every job it passes finishes later."],
  ["Expedite", "Carbon’s word for paying a supplier to deliver sooner. Each truck can be brought in once."],
  ["Goodwill", "How much customers trust you, 0 to 100. On-time orders raise it; late and lost orders lower it."]
];
