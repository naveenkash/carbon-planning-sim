// SPDX-License-Identifier: AGPL-3.0-only
import { away } from "../common/away.ts";
import { useScreen } from "../screen/screen.tsx";
import { RunOver } from "./RunOver.tsx";
import { WeekPaper } from "./WeekPaper.tsx";

export function WeekResult() {
  const { mode, over, report } = useScreen();
  return (
    <section
      className={`result ${over ? "paper" : "news"}`}
      role="dialog"
      aria-label="Week result"
      {...away(mode !== "debrief")}
    >
      {report && !over && <WeekPaper />}
      {report && over && <RunOver />}
    </section>
  );
}
