// SPDX-License-Identifier: AGPL-3.0-only
// Finds the routine's numbers by trying many sets on the same runs and moving toward the ones that score best
// (the cross-entropy method). Prints the best set after each round; nothing is written to the source.
// Usage: node scripts/gym/tune.mjs [--rounds 8] [--sets 24] [--runs 100] [--from 1000] [--planner routine]
import { spawn } from "node:child_process";
import { availableParallelism } from "node:os";

const args = process.argv.slice(2);
const flag = (name, fallback) => {
  const at = args.indexOf(`--${name}`);
  return at >= 0 ? args[at + 1] : fallback;
};
const rounds = Number(flag("rounds", 8));
const sets = Number(flag("sets", 24));
const runs = Number(flag("runs", 100));
const from = Number(flag("from", 1000));
const planner = flag("planner", "routine");
const spread = flag("spread", "1");
const workers = Math.max(1, availableParallelism() - 2);

/** Each number's range, and where the search starts. */
const SPACE = {
  bikeLate: [0, 7, 3, 3],
  partEarly: [0, 14, 4, 5],
  buyEarly: [0, 14, 2, 4],
  trimBike: [0, 14, 7, 4],
  trimPart: [0, 28, 14, 6],
  trimBuy: [0, 28, 14, 6],
  helpWelder: [0, 160, 50, 40],
  helpBench: [0, 160, 50, 40],
  eveningWelder: [20, 300, 100, 60],
  eveningBench: [20, 300, 120, 60]
};
const names = Object.keys(SPACE);
let mean = Object.fromEntries(names.map((name) => [name, SPACE[name][2]]));
let wide = Object.fromEntries(names.map((name) => [name, SPACE[name][3]]));
const start = flag("start", null);
if (start) mean = { ...mean, ...JSON.parse(start) };

const normal = () => Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random());
const draw = () =>
  Object.fromEntries(
    names.map((name) => {
      const [low, high] = SPACE[name];
      return [name, Math.round(Math.min(high, Math.max(low, mean[name] + wide[name] * normal())))];
    })
  );

const seeds = Array.from({ length: runs }, (_, i) => from + i).join(",");
function score(knobs) {
  return new Promise((resolve, reject) => {
    const child = spawn(
      process.execPath,
      ["scripts/gym/run.mjs", "episode", planner, spread, seeds, JSON.stringify(knobs)],
      {
        stdio: ["ignore", "pipe", "inherit"]
      }
    );
    let out = "";
    child.stdout.on("data", (chunk) => (out += chunk));
    child.on("error", reject);
    child.on("close", () => {
      const rows = out
        .split("\n")
        .filter((line) => line.startsWith("{"))
        .map((line) => JSON.parse(line));
      resolve(rows.reduce((sum, row) => sum + row.score, 0) / Math.max(1, rows.length));
    });
  });
}
async function scoreAll(list) {
  const results = Array.from({ length: list.length });
  let next = 0;
  await Promise.all(
    Array.from({ length: Math.min(workers, list.length) }, async () => {
      while (next < list.length) {
        const i = next++;
        results[i] = await score(list[i]);
      }
    })
  );
  return results;
}

/** The values each number is tried at when one number is moved at a time. Dates in the plan fall on Sundays, so a day count only matters by the week. */
const GRID = {
  bikeLate: [0, 7],
  partEarly: [0, 7, 14],
  buyEarly: [0, 7, 14],
  trimBike: [0, 7, 14],
  trimPart: [0, 7, 14, 21],
  trimBuy: [0, 7, 14, 21, 28],
  helpWelder: [0, 15, 30, 45, 60, 80, 110, 1000],
  helpBench: [0, 15, 30, 45, 60, 80, 110, 1000],
  eveningWelder: [30, 45, 60, 75, 90, 110, 140, 1000],
  eveningBench: [45, 60, 80, 100, 130, 170, 1000]
};

let best = { score: -Infinity, knobs: mean };
if (flag("method", "cem") === "grid") {
  // One number at a time, every value on its grid, the others held; again until a whole pass changes nothing.
  let knobs = { ...mean };
  for (let pass = 1; pass <= rounds; pass++) {
    let changed = false;
    for (const name of names) {
      const tries = [...new Set([knobs[name], ...GRID[name]])];
      const scores = await scoreAll(tries.map((value) => ({ ...knobs, [name]: value })));
      const top = scores.indexOf(Math.max(...scores));
      // The value in hand stays unless another is clearly better: a tie is noise.
      if (tries[top] !== knobs[name] && scores[top] > scores[0] + 15) {
        knobs = { ...knobs, [name]: tries[top] };
        changed = true;
      }
      console.log(
        `pass ${pass} ${name}: ${tries.map((value, i) => `${value}=${Math.round(scores[i])}`).join(" ")} -> ${knobs[name]}`
      );
    }
    if (!changed) break;
  }
  console.log("best", JSON.stringify(knobs));
  process.exit(0);
}
for (let round = 1; round <= rounds; round++) {
  const list = [{ ...mean }, ...Array.from({ length: sets - 1 }, draw)];
  const scores = await scoreAll(list);
  const ranked = list.map((knobs, i) => ({ knobs, score: scores[i] })).sort((a, b) => b.score - a.score);
  const elite = ranked.slice(0, Math.max(3, Math.floor(sets / 5)));
  if (ranked[0].score > best.score) best = ranked[0];
  for (const name of names) {
    const values = elite.map((entry) => entry.knobs[name]);
    const centre = values.reduce((sum, value) => sum + value, 0) / values.length;
    const spreadNow = Math.sqrt(values.reduce((sum, value) => sum + (value - centre) ** 2, 0) / values.length);
    mean[name] = Math.round(centre);
    // Never quite still: a number that all the best sets agree on can still be wrong by one.
    wide[name] = Math.max(spreadNow, SPACE[name][3] * 0.08);
  }
  console.log(
    `round ${round}: centre ${Math.round(scores[0])}, best ${Math.round(ranked[0].score)}, so far ${Math.round(best.score)} ${JSON.stringify(best.knobs)}`
  );
}
console.log("mean", JSON.stringify(mean));
