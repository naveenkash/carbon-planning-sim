// SPDX-License-Identifier: AGPL-3.0-only
// Bundles the agent's endpoint into api/plan.js, the one file Vercel runs as a function.
// It is bundled here because the game's rules reach Carbon's source by names only this project's build knows.
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const root = (path) => fileURLToPath(new URL(`../${path}`, import.meta.url));
const NAMES = [
  [/^@engine$/, () => root("src/engine/index.ts")],
  [
    /^@carbon\/(planning|utils|database)\/(.*)$/,
    (match) => root(`external/carbon/packages/${match[1]}/src/${match[2]}`)
  ]
];

await build({
  entryPoints: [root("server/vercel.ts")],
  outfile: root("api/plan.js"),
  bundle: true,
  platform: "node",
  target: "node22",
  format: "esm",
  logLevel: "error",
  // Some of what is bundled was written for CommonJS and asks for `require`.
  banner: { js: 'import { createRequire as __cr } from "node:module"; const require = __cr(import.meta.url);' },
  plugins: [
    {
      name: "carbon-names",
      setup(pack) {
        for (const [name, to] of NAMES) {
          pack.onResolve({ filter: name }, (args) =>
            pack.resolve(to(args.path.match(name)), { kind: args.kind, resolveDir: root(".") })
          );
        }
      }
    }
  ]
});
