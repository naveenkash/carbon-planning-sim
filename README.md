# Due Date

A game that teaches production planning and scheduling. You run a small bike
workshop for eight weeks: each week you decide what to make, what to buy and
who works where, then watch the week play out on a 3D shop floor and read what
your plan did.

![A week playing: the shop floor, the list of what is happening, and the week's schedule](docs/week.jpg)

The planning and scheduling are not the game's own. The tickets for what to
make and buy (MRP) and the shop-floor schedule come from
[Carbon](https://github.com/crbnos/carbon)'s real planning engine. Carbon is a
git submodule in `external/carbon`, and the game runs its planner and scheduler
from source, in the browser. What you learn here is how the real app behaves.

What the game adds is the part a planner does by hand: deciding which tickets
to act on, when, and who works where. You can make those decisions yourself,
or ask the built-in planner or an AI agent to suggest them; every suggestion
is still checked with Carbon's planner and scheduler.

## Play

You need [Node](https://nodejs.org) 22 or newer and [pnpm](https://pnpm.io).

```bash
git clone --recurse-submodules https://github.com/naveenkash/carbon-planning-sim.git
cd carbon-planning-sim
pnpm install
pnpm dev
```

Then open the address `pnpm dev` prints. The first run starts a tour that
teaches the first week one task at a time; "How to play" opens it again.

Add `?seed=42` to the address to play a given shop: the same seed always deals
the same customers, orders and luck.

## How a week works

![Planning a week: customer orders on the left, the plan on the right, your changes at the bottom](docs/plan.jpg)

1. **Orders arrive.** Customers order bikes with a due day and a price. Some
   weeks bring trouble too: a broken machine, a late supplier, a person out sick.
2. **Plan.** Carbon's planner compares the orders with your stock and writes a
   ticket for each thing to make or buy. Nothing happens until you act on one.
   - **Tickets.** Start job on a MAKE ticket, Order parts on a BUY ticket. Each
     ticket names the customer order it is for.
   - **Stock.** What is on the shelf, on the way and already promised, in a 3D
     warehouse. Set a reorder rule for a part here.
   - **Jobs.** The order the stations take your jobs in and why, the hours of
     work each holds, and the day it will be done. Change a job's deadline type
     or priority.
   - **People.** Four people, each trained on two stations. Choose where each
     works on each day, on this page or by picking a person up on the floor.
     A station with nobody at it makes nothing. Train a person on another
     station, or add a second machine.
   - **More hours and other moves.** Drop a Saturday or Evenings token on a
     station, ask a supplier to deliver sooner, or decline an order you cannot
     make.

   - **Ask the agent.** An AI agent (Claude) plans the week for you. It reads
     the orders, the stock and the crew, tries plans on a copy of the week
     with Carbon's planner and scheduler, and shows each thing it checks as
     it works. Its plan is listed on the Planner page with a reason for every
     change; nothing changes until you press Apply plan, and each change can
     be undone. If the agent cannot be reached, "Plan by the rules" plans the
     week with the game's own planner. See [The planning agent](#the-planning-agent).

   Every change is explained in the card at the bottom: what it did to the
   queue, the due days and your costs. Undo and Redo step through the week's
   changes.
3. **Run the week.** Carbon's scheduler places every job step on its station,
   hour by hour, and the floor plays it. A list names each thing as it happens
   and why. The timeline is the week's schedule: a lane for each station, a
   block for each step. You can stop the clock a few times a week to change
   the plan.
4. **Read the result.** Every charge is listed, with the one rule that decided
   the week and what to try next. A paper prints what your customers said.

After eight weeks the game scores your cash and goodwill beside what Carbon's
planner would have earned by following every ticket.

## The planning agent

The agent is optional: without it the game plays the same, and the Planner page
plans by the game's own rules.

To turn it on, copy `.env.example` to `.env.local` and put a Claude API key in
`ANTHROPIC_API_KEY`. The key is read by the server only and never reaches a
browser. `pnpm dev` then answers `/api/plan` itself; on Vercel the same code
runs as a function, with the key set in the project's settings.

A planned week takes about a minute and a half and costs about $0.40 with the
default model, so the server limits what a visitor can ask for. Each is a
setting in `.env.example`:

| Limit | Default |
| --- | --- |
| Plans one visitor may ask for | 8 an hour, 24 a day |
| Plans all visitors together may ask for | 200 a day |
| Plans being made at once | 4 |
| What one plan may use | 400,000 tokens read, 50,000 written, 4 minutes |

The server also refuses requests from other websites and anything larger than
a real run, and `AGENT_OFF=1` switches the agent off. These counts are kept in
memory, so on a host that runs several copies they slow abuse but do not cap
it. Set a spending limit on the key's workspace in the Claude Console, and a
rate limit on `/api/plan` in the host's firewall.

## The gym

The gym plays whole runs with no screen, to compare planners and to tune the
game's own. It can draw workshops with other bills of material, hours and
shelves, so a planner is not judged on one shop alone.

```bash
pnpm gym:eval routine --runs 200   # score a planner: book, routine or search
pnpm gym:tune                      # find the rules planner's numbers again
pnpm gym play new --seed 7         # play a run a week at a time from the command line
pnpm gym agent 0 3                 # play seed 3 of the usual shop with the agent
```

The last one needs `pnpm dev` running with a key, and spends about $3 of API
credit a run. It asks `http://localhost:5173/api/plan`; give another address
as a last argument if the dev server is on another port.

## Controls

| Where | Control |
| --- | --- |
| The floor | Drag to look around, scroll to zoom, right-drag to move. A wall between you and the floor drops out of the way. |
| Planning | `Ctrl`/`Cmd`+`Z` undoes, with `Shift` redoes. The left and right arrow keys step through the week's changes. |
| The week | `Space` pauses. The arrow keys jump from one event to the next. Drag the timeline to go back and forth. |
| Anywhere | `H` hides the panels. `Esc` closes what is open. Every control says what it does when the pointer rests on it. |

"Products" shows what each bike is made of, the stations it visits and how long
each takes. "Words" explains every planning term the game uses. "Reset" goes
back to week 1 of the same shop; "New run" opens a new one.

## Layout

| Folder | What it holds |
| --- | --- |
| `external/carbon/` | Carbon, as a git submodule pinned to one commit. Never edited here. |
| `src/engine/` | The simulator: it turns a small shop into the inputs Carbon's MRP and scheduler take, and runs them in a browser. `api.d.ts` is the part the game uses. |
| `src/game/` | The game's rules: moves, the week step, money, and the game's own planner. Pure and tested. |
| `src/agent/` | The planning agent: what Claude is told, its tools, the loop, and the stream that carries its work to the screen. |
| `server/` | The agent's endpoint: who may ask, what a plan may cost, and the call to Claude. |
| `src/floor/` | `playback.ts` says what the floor shows at any instant of a week and `story.ts` tells the week as events. `scene/` draws it with three.js, one file per thing on the floor. |
| `src/ui/` | The React screen: `App.tsx`, the screen's state in `screen/`, and one folder per part of the screen. |
| `src/sound/` | The game's sounds, made in the browser. |
| `art/` | The models, built in Blender by script. `factory.py` builds the workshop from the `workshop/` package, `environment.py` the land round it from `surroundings/`: one module per kind of thing. |
| `public/models/` | The models, compressed, and `layout.json`. Committed, so a build needs no Blender. |
| `scripts/` | `typecheck-engine.mjs`, `compress-models.mjs`, `balance.ts` and its runner. `gym/` scores and tunes planners, and `build-api.mjs` bundles the agent's endpoint for Vercel. |

## Commands

```bash
pnpm test          # rules, playback and the engine contract
pnpm typecheck
pnpm lint          # oxlint
pnpm format        # oxfmt, also sorts imports
pnpm check         # format, lint, both typechecks and the tests: what CI runs
pnpm build
pnpm balance 500   # play 500 seeded runs with fixed strategies
pnpm gym:eval routine --runs 200   # score a planner on 200 randomized workshops; see The gym
pnpm typecheck:engine   # src/engine against Carbon's source
pnpm update-carbon      # move external/carbon to Carbon's newest main
blender -b -P art/factory.py       # rebuild the workshop's models in art/out
blender -b -P art/environment.py   # rebuild the land round it
pnpm models                        # compress art/out into public/models, which the game loads
```

How the code is laid out and the rules it follows are in [AGENTS.md](AGENTS.md).

## Keeping in step with Carbon

`external/carbon` is pinned to one Carbon commit. `pnpm update-carbon` moves it
to Carbon's newest `main`; then run the checks and commit the new pin.

- `pnpm typecheck:engine` compiles `src/engine` against Carbon's source and
  proves `src/engine/api.d.ts` still says what the engine does.
- `src/game/engine-contract.test.ts` stores what the engine plans and schedules
  for a fixed shop, so a Carbon change that alters an outcome fails a test.
- The build stops if Carbon's planner starts to import server-only code.

Two small files in `src/engine` restate rules that Carbon keeps inside
server-only files, so they cannot be imported: `job-order.ts` (the order jobs
are scheduled in, from `run-schedule.ts`) and `planning-periods.ts` (the
planning weeks, from `mrp.ts`). If Carbon changes either rule, change it here.

If `external/carbon` is empty after a clone, run `git submodule update --init`.

## Licence

AGPL-3.0-only, the licence of the Carbon code this game runs.
