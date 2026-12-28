// SPDX-License-Identifier: AGPL-3.0-only
// Runs balance.ts through Vite, so it finds the engine and Carbon's source the way the game does.
import { createServer } from "vite";

const server = await createServer({
  server: { middlewareMode: true, hmr: false },
  appType: "custom",
  logLevel: "error"
});
try {
  await server.ssrLoadModule("/scripts/balance.ts");
} finally {
  await server.close();
}
