// SPDX-License-Identifier: AGPL-3.0-only
// Builds Carbon's planning simulator into engine/ so the game runs the
// product's own MRP and scheduler. Usage:
//   node scripts/sync-engine.mjs [path-to-carbon-checkout]
// Without a path it reads CARBON_PATH, then ../../carbon-org/carbon.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, statSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const carbon = resolve(
  process.argv[2] ??
    process.env.CARBON_PATH ??
    resolve(root, "../../carbon-org/carbon")
);
const entry = resolve(carbon, "packages/planning/src/simulator/index.ts");
if (!existsSync(entry)) {
  console.error(
    `No simulator at ${entry}.\nPass the path of a Carbon checkout that has packages/planning/src/simulator.`
  );
  process.exit(1);
}

const git = (...args) =>
  execFileSync("git", ["-C", carbon, ...args], { encoding: "utf8" }).trim();

const out = resolve(root, "engine");
mkdirSync(out, { recursive: true });

// Server-only modules must never reach the game. If the facade starts to
// import one, the build fails here instead of shipping it to a browser.
const SERVER_ONLY = /^(pg|pg-.*|kysely|@logtape\/.*|node:.*|fs|path|crypto|postgres)$/;
const result = await build({
  entryPoints: [entry],
  outfile: resolve(out, "simulator.js"),
  bundle: true,
  format: "esm",
  platform: "browser",
  target: "es2022",
  legalComments: "none",
  metafile: true,
  banner: {
    js: "// SPDX-License-Identifier: AGPL-3.0-only\n// Built from Carbon (github.com/crbnos/carbon) by scripts/sync-engine.mjs. Do not edit."
  },
  plugins: [
    {
      name: "no-server-code",
      setup(b) {
        b.onResolve({ filter: /.*/ }, (args) =>
          SERVER_ONLY.test(args.path)
            ? {
                errors: [
                  {
                    text: `The simulator imports server-only "${args.path}" from ${args.importer}`
                  }
                ]
              }
            : null
        );
      }
    }
  ]
});

// engine/simulator.d.ts is this game's view of the facade. Carbon's own
// compiler proves that each type and function in it is the same as Carbon's.
const NAMES = {
  types: [
    "Scenario",
    "ScenarioItem",
    "ScenarioJob",
    "ScenarioPolicy",
    "ScenarioRoutingStep",
    "ScenarioWorkCenter",
    "ScenarioProcess",
    "ScenarioPerson",
    "ScenarioAssignment",
    "PlanResult",
    "PlannedOrderView",
    "ChangeMessage",
    "ScheduleResult",
    "ScheduledJobView",
    "ScheduledOperationView",
    "JobOrderRule",
    "CalendarWindow"
  ],
  values: [
    "MANUAL_POLICY",
    "scenarioItem",
    "emptyScenario",
    "planScenario",
    "scheduleScenario",
    "releasePlannedOrder",
    "plantTime",
    "plantDays"
  ]
};
const contractDir = resolve(root, "node_modules/.cache/engine-contract");
mkdirSync(contractDir, { recursive: true });
const checks = [
  ...NAMES.types.map((n) => `Same<Carbon.${n}, Game.${n}>`),
  ...NAMES.values.map((n) => `Same<typeof Carbon.${n}, typeof Game.${n}>`)
];
writeFileSync(
  resolve(contractDir, "contract.ts"),
  `import type * as Carbon from ${JSON.stringify(entry)};
import type * as Game from ${JSON.stringify(resolve(out, "simulator.d.ts"))};
// Mutually assignable, wrapped so a union is compared whole.
type Same<A, B> = [A] extends [B] ? ([B] extends [A] ? true : never) : never;
export const checks: [
  ${checks.join(",\n  ")}
] = [${checks.map(() => "true").join(", ")}];
`
);
writeFileSync(
  resolve(contractDir, "tsconfig.json"),
  JSON.stringify({
    extends: resolve(carbon, "packages/planning/tsconfig.json"),
    compilerOptions: { noEmit: true, rootDir: "/", skipLibCheck: true },
    include: [],
    files: [resolve(contractDir, "contract.ts")]
  })
);
try {
  execFileSync(
    resolve(carbon, "packages/planning/node_modules/.bin/tsc"),
    ["-p", resolve(contractDir, "tsconfig.json")],
    { stdio: "pipe", encoding: "utf8" }
  );
} catch (error) {
  console.error(
    "engine/simulator.d.ts no longer matches Carbon's simulator. A 'never' below names the type that changed:\n"
  );
  console.error(error.stdout || error.message);
  process.exit(1);
}

const dirty = git("status", "--porcelain", "--", "packages/planning", "packages/database/src", "packages/utils/src") !== "";
const source = {
  repository: "https://github.com/crbnos/carbon",
  commit: git("rev-parse", "HEAD"),
  branch: git("rev-parse", "--abbrev-ref", "HEAD"),
  // True when the build includes changes that are not in that commit.
  uncommittedChanges: dirty,
  inputs: Object.keys(result.metafile.inputs).length,
  bytes: statSync(resolve(out, "simulator.js")).size
};
writeFileSync(resolve(out, "source.json"), `${JSON.stringify(source, null, 2)}\n`);
console.log(`engine/ built from ${source.branch}@${source.commit.slice(0, 10)}${dirty ? " + uncommitted changes" : ""}: ${source.bytes} bytes from ${source.inputs} files`);
