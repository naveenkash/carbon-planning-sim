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
  or pointed at), `useMoves` (the player's moves and undo), `usePlayback` (a week as it plays), `useResult`,
  `useKeys`, `useTour`. A hook takes the hooks before it and never reads one that comes later.
- Every other component reads what it needs with `useScreen()`. Do not pass screen state down as props, and do not
  add a second store. New state goes in the hook of its subject.
- One component per file, named for what the player sees, in the folder of its part of the screen:
  `layout/` (top bar, station chips, change panel), `plan/` (orders and the Plan tabs), `week/` (the week as it
  plays and its result), `dialogs/`, `common/` (small pieces used everywhere).
- A component's stylesheet sits beside it. Shared styles are in `styles.css`.
- Words the player reads are plain, short and one sentence in a tooltip. No floating labels over the 3D scene.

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

- `usePlayback.ts` and `useMoves.ts` are still about 300 lines each, and the hooks hand each other wide objects.
- `src/engine/job-order.ts` and `planning-periods.ts` restate two rules Carbon keeps in server-only files.
