// SPDX-License-Identifier: AGPL-3.0-only
// Plays many runs with one planner, on every core, and prints how it did.
// Usage: node scripts/gym/evaluate.mjs <planner> [--runs 60] [--from 1] [--spread 1] [--knobs '{"earlyDays":7}'] [--json]
import { spawn } from "node:child_process";
import { availableParallelism } from "node:os";

export function evaluate({
  planner,
  runs = 60,
  from = 1,
  spread = 1,
  knobs = null,
  workers = Math.max(1, availableParallelism() - 2)
}) {
  const seeds = Array.from({ length: runs }, (_, i) => from + i);
  const lanes = Array.from({ length: Math.min(workers, runs) }, () => []);
  seeds.forEach((seed, i) => lanes[i % lanes.length].push(seed));
  return Promise.all(
    lanes.map(
      (lane) =>
        new Promise((resolve, reject) => {
          const args = ["scripts/gym/run.mjs", "episode", planner, String(spread), lane.join(",")];
          if (knobs) args.push(JSON.stringify(knobs));
          const child = spawn(process.execPath, args, { stdio: ["ignore", "pipe", "inherit"] });
          let out = "";
          child.stdout.on("data", (chunk) => (out += chunk));
          child.on("error", reject);
          child.on("close", (code) =>
            code === 0
              ? resolve(
                  out
                    .split("\n")
                    .filter((line) => line.startsWith("{"))
                    .map((line) => JSON.parse(line))
                )
              : reject(new Error(`A worker stopped with code ${code}`))
          );
        })
    )
  ).then((parts) => parts.flat().sort((a, b) => a.seed - b.seed));
}

export function summary(rows) {
  const scores = rows.map((row) => row.score).sort((a, b) => a - b);
  const at = (q) => scores[Math.floor((scores.length - 1) * q)];
  const mean = (pick) => rows.reduce((sum, row) => sum + pick(row), 0) / rows.length;
  const kept = {};
  for (const row of rows) for (const [kind, n] of Object.entries(row.kept ?? {})) kept[kind] = (kept[kind] ?? 0) + n;
  return {
    runs: rows.length,
    mean: Math.round(mean((row) => row.score)),
    p10: at(0.1),
    median: at(0.5),
    p90: at(0.9),
    onTime: +mean((row) => row.onTime).toFixed(1),
    late: +mean((row) => row.late).toFixed(1),
    lost: +mean((row) => row.lost).toFixed(1),
    goodwill: +mean((row) => row.goodwill).toFixed(1),
    bankrupt: rows.filter((row) => row.weeks < 8).length,
    stars: [0, 1, 2, 3]
      .map((n) => rows.filter((row) => [12000, 24000, 33000].filter((s) => row.score >= s).length === n).length)
      .join("/"),
    seconds: +mean((row) => row.seconds).toFixed(1),
    kept: Object.fromEntries(Object.entries(kept).map(([kind, n]) => [kind, +(n / rows.length).toFixed(2)]))
  };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  const flag = (name, fallback) => {
    const at = args.indexOf(`--${name}`);
    return at >= 0 ? args[at + 1] : fallback;
  };
  const planner = args[0] ?? "routine";
  const rows = await evaluate({
    planner,
    runs: Number(flag("runs", 60)),
    from: Number(flag("from", 1)),
    spread: Number(flag("spread", 1)),
    knobs: flag("knobs", null) ? JSON.parse(flag("knobs")) : null
  });
  if (args.includes("--json")) console.log(JSON.stringify(rows));
  else console.log(planner, JSON.stringify(summary(rows)));
}
