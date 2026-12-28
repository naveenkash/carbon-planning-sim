# Due Date: how the code is laid out

A planning and scheduling game on Carbon's real engine. Truth is what runs: types, code, tests and the linter.
This page holds only what they cannot say.

## Layers

Each layer imports only from the ones above it in this list. The linter stops a cycle; the direction is on you.

| Layer | Folder | What it is |
| --- | --- | --- |
| Carbon | `external/carbon/` | A git submodule. Never edit it here. |
| Engine | `src/engine/` | The simulator on Carbon's MRP and scheduler. The game sees it only through `@engine` (`api.d.ts`). |
| Rules | `src/game/` | Moves, the week step, money, wording. Pure functions: no React, no three.js, no browser. |
| Agent | `src/agent/` | The planning agent: what Claude is told, its tools, and the loop. No React, no browser, no API key. |
| Server | `server/` | The agent's endpoint: who may ask, what one plan may cost, and the call to Claude. Nothing in `src/` imports it. |
| Sound | `src/sound/` | Sounds made in the browser. |
| Floor | `src/floor/` | What the floor shows at an instant (`playback.ts`, `story.ts`), and the three.js scene that draws it. |
| Screen | `src/ui/` | React. Reads the rules and the floor; nothing imports it. |

## The floor (`src/floor/`)

- `playback.ts`, `story.ts`, `verdict.ts`, `queues.ts` and `bays.ts` are pure and tested. Where something stands and
  what happened is decided here, never in the scene.
- `scene/FloorScene.ts` owns the parts and the order they draw in. Each part is one file: `stations`, `figures`,
  `movers`, `stock`, `hands`, `rings`, `walls`, `lighting`, `camera`. Shared things (renderer, camera, layout,
  pointer) are on `stage.ts`.
- `Floor.tsx` is the only React file: it opens the scene, feeds it a frame, and hands the screen a small handle.
- Nothing snaps. A new position or size eases with `damp`; a part that jumps is a fault.
- A new object must face the way it travels and stand clear of everything: run the game and look.

## The screen (`src/ui/`)

- `App.tsx` lays out the screen. It holds no state.
- State lives in `screen/`. `useScreenState()` runs once in `App` and calls one hook per subject, in this order:
  `useGame` (the run and its mode), `usePlanData` (what the plan holds), `useCustomerCalls`, `useView` (what is open
  or pointed at), `useMoves` (the player's moves and undo), `useAdvice` (the planner's suggested week),
  `usePlayback` (a week as it plays), `useResult`, `useKeys`, `useTour`. A hook takes the hooks before it and never reads one that comes later.
- Every other component reads what it needs with `useScreen()`. Do not pass screen state down as props, and do not
  add a second store. New state goes in the hook of its subject.
- One component per file, named for what the player sees, in the folder of its part of the screen:
  `layout/` (top bar, station chips, change panel), `plan/` (orders and the Plan tabs), `week/` (the week as it
  plays and its result), `dialogs/`, `common/` (small pieces used everywhere).
- A component's stylesheet sits beside it. Shared styles are in `styles.css`.
- Words the player reads are plain, short and one sentence in a tooltip. No floating labels over the 3D scene.

## The planner (`src/game/advisor.ts`) and the gym (`scripts/gym/`)

- `advise` gives the moves behind the Apply plan button. It is rules (`routine`) and then a search that keeps a
  change only when the weeks ahead come out better with it. The screen runs it in `advice.worker.ts`, never on
  the page's own thread.
- The search plays the weeks ahead on `unseen` futures. It must never play the run's own next Monday: that is
  reading the cards.
- `env.ts` is the game as an environment (`reset`, `step`, `observe`); `worlds.ts` draws workshops with other
  bills, hours and shelves. The gym plays them: `pnpm gym:eval <planner>`, `pnpm gym:tune`, `pnpm gym play`.
- The routine's numbers (`KNOBS`) come from `pnpm gym:tune` on seeds 1000 and up. Judge a change to the planner
  on seeds below 1000, which it was never tuned on, and say the score before and after.
- `.claude/skills/plan-the-week/SKILL.md` holds what the gym has found so far, for an agent that plans by hand.

## The agent (`src/agent/`, `server/`)

- The agent plans a Monday when the player asks. `planWeek` in `agent.ts` is the loop: Claude reads the week,
  tries plans with `try_plan` and `play_ahead` (`tools.ts`), and hands one over with `submit_plan`.
- `prompt.ts` tells the model the rules of the game, with every number read from `economy.ts`. It must not tell
  the model how to win: no "start bikes late", no named person for a station. That is the agent's own work.
- Nothing the model writes is trusted. `moves.ts` rebuilds each move field by field, and the game still refuses
  one that breaks a rule. A tool is run only from a turn that stopped to use a tool.
- `play_ahead` plays on `unseen` futures, like the search: never the run's own next Monday.
- `server/model.ts` is the only code that talks to Claude and the only place the key is read. `server/plan.ts`
  is the endpoint: it checks the request, then plans and streams. The dev server answers `/api/plan` with it
  (`server/dev.ts`), and `pnpm build` bundles `server/vercel.ts` into `api/plan.js` for Vercel.
  The key is `ANTHROPIC_API_KEY`, in `.env.local` on a machine and in the project's settings on Vercel.
- What the agent does crosses to the screen one JSON object a line. `wire.ts` writes and reads it for the
  server, the screen and the gym alike: do not parse the stream anywhere else.
- Every plan costs money, so the endpoint turns away what it can before the model is reached: `server/limits.ts`
  counts plans by visitor and for everyone and refuses a browser on another site, `model.ts` stops a plan that
  reads, writes or runs too long, and `guard.ts` holds what a
  browser sends to the size of a real run. A visitor is the address the host gives, never a header a browser
  can write. The counts are in memory: on Vercel the firewall's rate limit and a spending limit on the key are
  what hold across copies of the function.
- The loop reaches the model through `ask`, so a test plays a scripted model (`agent.test.ts`) and spends nothing.
- `advisor.ts` (rules and search) is now the fallback for a week the agent cannot plan, and the gym's baseline.

## Conventions

- TypeScript strict. No `any`. Imports carry the file extension.
- `pnpm format` decides layout and import order; do not argue with it in review.
- Every file starts with `// SPDX-License-Identifier: AGPL-3.0-only`.
- A rule of the game gets a test beside it (`x.ts`, `x.test.ts`). Test the edge, not the happy path.
- Comments say why, or what the player sees. Not what the next line does.
- No customer, company or brand names: the game's customers are made up.

## Before a commit

```bash
pnpm check   # format, lint, both typechecks, tests
pnpm build
```

The pre-commit hook runs the quick part (`pnpm install` wires it up). For anything that moves or is drawn, also
play it in the running game.

## Art

- `art/factory.py` and `art/environment.py` are entry scripts only. The builders are modules of `art/workshop/` and
  `art/surroundings/`: one module per kind of thing, and a module imports only from modules that do not import it.
- Blender writes the models to `art/out` (not committed). `pnpm models` compresses them into `public/models`,
  which the game loads and is committed. The game's loader has the decoder for them (`src/floor/scene/world.ts`).
- Both steps are repeatable: the same script writes the same bytes. After a change that should not alter a model,
  rebuild, run `pnpm models` and check `git status` shows no file in `public/models` changed.
- The game waits only for the models the first picture needs. A station's running and broken-down models and the
  land round the workshop load after the floor is shown, so a model added to the first set makes every player wait.
- A model is asked for by the version of the whole set (`modelUrl`), and `vercel.json` lets a browser keep it for
  good. Ask for a file in `public/models` only through `modelUrl`, or a browser keeps an old one.
- `build.py` in each package says what is built and in what order.

## Known debt

- `explain.ts` is near 800 lines: the wording of every move in one file.
- `usePlayback.ts` and `useMoves.ts` are still about 300 lines each, and the hooks hand each other wide objects.
- `src/engine/job-order.ts` and `planning-periods.ts` restate two rules Carbon keeps in server-only files.
