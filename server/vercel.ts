// SPDX-License-Identifier: AGPL-3.0-only
// The agent's endpoint as Vercel runs it. `pnpm build` bundles this file into api/plan.js.
import { handle } from "./plan.ts";

/** A week takes the agent a minute or two. */
export const config = { maxDuration: 300 };

// Only the request is passed on: whatever else a host hands a handler is not an address to believe.
export default { fetch: (request: Request) => handle(request) };
