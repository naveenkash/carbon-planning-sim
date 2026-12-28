# Due Date

A game about planning and scheduling a small bike workshop. You have eight
weeks. Each week you decide what to release, where to add hours and which job
to rush, call the day each job will finish, and then watch the week play out.

The game holds no planning rules of its own. MRP suggestions and the shop-floor
schedule come from [Carbon](https://github.com/crbnos/carbon)'s real planning
engine. Carbon is a git submodule in `external/carbon`, and the game runs its
planner and scheduler from source.

## Play

```bash
git clone --recurse-submodules <this repo>
pnpm install
pnpm dev
```

Add `?seed=42` to the address to play a given run; the same seed always deals
the same orders and the same luck.

The workshop is a 3D scene. Drag to look around, scroll to zoom, right-drag to
move. A wall between you and the floor drops out of the way.

- **Planning.** Every change you make is explained in the card at the bottom:
  what it did to the queue, the due dates and your fees. Undo and Redo (or the
  arrow keys) step through the week's changes. Click a station's name to choose
  its hours. Every control says what it does when the pointer rests on it.
  The Plan panel has a page for each of Carbon's planning screens: Materials
  (Material Planning), Jobs (Priorities) and People (Resource Planning).
- **People.** Four people, each trained on two stations. Choose where each one
  works on each weekday. A station with nobody at it makes nothing. Two people
  at one station share the labor of each job. The page also shows each
  station's capacity: its staffed hours and how much of them the released jobs
  fill.
- **The week.** While a week plays, a list names each thing as it happens and
  why, and a panel shows what each station is doing at that instant and who is
  at it. The timeline is the week's schedule: a lane for each station, a block
  for each step. Drag it to move back and forth; the arrow keys jump from one
  event to the next, and space pauses. Playback slows at each event.
- `H` hides the panels. "How to play" walks through the screen again.

## How a week works

1. **Orders arrive.** Some weeks bring trouble too: a broken machine, a late
   supplier, a rush order, a person out sick.
2. **Plan.** MRP's suggestions are the dashed cards. Drag one onto the floor to
   release it: a Make becomes a job, a Buy becomes a truck. Each ticket says
   which demand it is for. Move the crew to where the work is. Drop a shift token
   on a station for more hours. Rush a job to put it ahead of every promise.
   Expedite a truck. Decline an order you cannot make.
3. **Call it.** Pick the day you think each job finishes.
4. **Run.** Carbon's scheduler places every operation and the floor plays it.
5. **Debrief.** Every charge is listed, with the one rule that shaped the week.

## Layout

| Folder | What it holds |
| --- | --- |
| `external/carbon/` | Carbon, as a git submodule pinned to one commit. Never edited here. |
| `src/engine/` | The simulator: it turns a small shop into the inputs Carbon's MRP and scheduler take, and runs them in a browser. `api.d.ts` is the part the game uses. |
| `src/game/` | The game's rules: moves, the week step, money. Pure and tested. |
| `src/floor/` | `playback.ts` says what the floor shows at any instant of a week and `story.ts` tells the week as events. `scene/` draws it with three.js, one file per thing on the floor. |
| `src/ui/` | The React screen: `App.tsx`, the screen's state in `screen/`, and one folder per part of the screen. |
| `src/sound/` | The game's sounds, made in the browser. |
| `art/` | `factory.py` models the workshop in Blender and exports every model. |
| `public/models/` | The exported models and `layout.json`. Committed, so a build needs no Blender. |
| `scripts/` | `typecheck-engine.mjs`, `balance.ts` and its runner. |

## Commands

```bash
pnpm test          # rules, playback and the engine contract
pnpm typecheck
pnpm lint          # oxlint
pnpm format        # oxfmt, also sorts imports
pnpm check         # format, lint, both typechecks and the tests: what CI runs
pnpm build
pnpm balance 500   # play 500 seeded runs with fixed strategies
pnpm typecheck:engine   # src/engine against Carbon's source
pnpm update-carbon      # move external/carbon to Carbon's newest main
blender -b -P art/factory.py   # rebuild every model in public/models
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
