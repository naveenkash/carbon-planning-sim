// SPDX-License-Identifier: AGPL-3.0-only
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  base: "./",
  // The property tests play whole runs; on a busy machine one can pass the default five seconds.
  test: { include: ["src/**/*.test.ts"], environment: "node", testTimeout: 30_000 }
});
