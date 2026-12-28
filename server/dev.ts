// SPDX-License-Identifier: AGPL-3.0-only
// The agent's endpoint while developing: the dev server answers /api/plan with the same handler Vercel runs.
import type { IncomingMessage, ServerResponse } from "node:http";
import { loadEnv, type Plugin } from "vite";

/** The key and the limits are read from `.env.local` (or the shell) and stay in this process. */
export function agentEndpoint(): Plugin {
  return {
    name: "agent-endpoint",
    configureServer(server) {
      const env = loadEnv(server.config.mode, process.cwd(), "");
      for (const key of Object.keys(env).filter((name) => name === "ANTHROPIC_API_KEY" || name.startsWith("AGENT_"))) {
        if (env[key] && !process.env[key]) process.env[key] = env[key];
      }
      const answer = async (req: IncomingMessage, res: ServerResponse) => {
        const { handle } = (await server.ssrLoadModule("/server/plan.ts")) as {
          handle: (request: Request, connection?: string) => Promise<Response>;
        };
        const chunks: Buffer[] = [];
        let size = 0;
        for await (const chunk of req) {
          // The endpoint turns away anything this long; there is no call to hold more of it.
          if ((size += (chunk as Buffer).length) > 1_000_000) break;
          chunks.push(chunk as Buffer);
        }
        // The endpoint judges where a request came from by its headers, so it gets the browser's own.
        const headers = new Headers();
        for (const [name, value] of Object.entries(req.headers)) {
          if (typeof value === "string" && !["content-length", "connection", "transfer-encoding"].includes(name))
            headers.set(name, value);
        }
        const gone = new AbortController();
        res.on("close", () => gone.abort());
        const response = await handle(
          new Request(`http://${req.headers.host ?? "localhost"}/api/plan`, {
            method: req.method,
            headers,
            body: req.method === "POST" ? Buffer.concat(chunks) : undefined,
            signal: gone.signal
          }),
          req.socket.remoteAddress
        );
        res.statusCode = response.status;
        response.headers.forEach((value, name) => res.setHeader(name, value));
        // The agent's steps go to the browser as they are written, not when the plan is done.
        if (response.body) for await (const chunk of response.body) res.write(chunk);
        res.end();
      };
      server.middlewares.use("/api/plan", (req, res) => {
        answer(req, res).catch((error: unknown) => {
          server.config.logger.error(`agent endpoint: ${String(error)}`);
          if (!res.headersSent) res.statusCode = 500;
          res.end();
        });
      });
    }
  };
}
