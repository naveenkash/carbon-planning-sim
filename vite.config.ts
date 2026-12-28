// SPDX-License-Identifier: AGPL-3.0-only
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { agentEndpoint } from "./server/dev.ts";

// Carbon is a git submodule. Its planner and scheduler are read as source, under the names Carbon itself imports them by.
const carbon = (path: string) => fileURLToPath(new URL(`./external/carbon/packages/${path}`, import.meta.url));

/** A short hash of every model file. The game asks for models by it, so a host may cache them for good. */
function modelsVersion(): string {
  const folder = fileURLToPath(new URL("./public/models/", import.meta.url));
  const hash = createHash("sha256");
  for (const file of readdirSync(folder).sort()) hash.update(file).update(readFileSync(folder + file));
  return hash.digest("hex").slice(0, 12);
}

// Modules that need a server. If Carbon's planner starts to import one, the build stops instead of shipping it to a browser.
const SERVER_ONLY = /^(pg|pg-.*|kysely|@logtape\/.*|node:.*|fs|path|crypto|postgres)$/;

export default defineConfig({
  plugins: [
    react(),
    agentEndpoint(),
    {
      name: "no-server-code",
      enforce: "pre",
      resolveId(id, importer) {
        if (SERVER_ONLY.test(id) && importer?.includes("/external/carbon/")) {
          throw new Error(`Carbon's planner imports server-only "${id}" from ${importer}`);
        }
        return null;
      }
    }
  ],
  base: "./",
  define: { __MODELS__: JSON.stringify(modelsVersion()) },
  resolve: {
    alias: [
      { find: /^@engine$/, replacement: fileURLToPath(new URL("./src/engine/index.ts", import.meta.url)) },
      { find: /^@carbon\/planning\/(.*)$/, replacement: carbon("planning/src/$1") },
      { find: /^@carbon\/utils\/(.*)$/, replacement: carbon("utils/src/$1") },
      { find: /^@carbon\/database\/(.*)$/, replacement: carbon("database/src/$1") }
    ]
  },
  // The property tests play whole runs; on a busy machine one can pass the default five seconds.
  test: { include: ["src/**/*.test.ts", "server/**/*.test.ts"], environment: "node", testTimeout: 30_000 }
});
