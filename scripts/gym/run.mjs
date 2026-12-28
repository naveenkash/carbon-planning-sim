// SPDX-License-Identifier: AGPL-3.0-only
// Runs one of the gym's scripts through Vite, so it finds the engine and Carbon's source the way the game does.
// Usage: node scripts/gym/run.mjs <script> [args]
import { createServer } from "vite";

const script = process.argv[2];
const server = await createServer({
  server: { middlewareMode: true, hmr: false, ws: false, watch: null },
  appType: "custom",
  logLevel: "error"
});
try {
  await server.ssrLoadModule(`/scripts/gym/${script}.ts`);
} finally {
  await server.close();
}
