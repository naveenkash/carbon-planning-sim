// SPDX-License-Identifier: AGPL-3.0-only
// Typechecks src/engine against Carbon's source in external/carbon, and with it
// src/engine/contract.ts: the proof that the game's view of the engine is true.
// Carbon's own files are compiled by Carbon, with its packages installed. Here
// they are only read for their types, so an error inside external/ is not ours.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";

if (!existsSync("external/carbon/packages/planning/src")) {
  console.error("external/carbon is empty. Run: git submodule update --init");
  process.exit(1);
}
const run = spawnSync("node_modules/.bin/tsc", ["-p", "tsconfig.engine.json", "--pretty", "false"], {
  encoding: "utf8"
});
const errors = (run.stdout + run.stderr).split("\n").filter((line) => line.startsWith("src/"));
if (errors.length > 0) {
  console.error(errors.join("\n"));
  console.error(
    "\nThe engine no longer fits Carbon's source. A 'never' above names a type in src/engine/api.d.ts that changed."
  );
  process.exit(1);
}
console.log("src/engine fits Carbon's source.");
