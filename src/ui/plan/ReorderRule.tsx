// SPDX-License-Identifier: AGPL-3.0-only
import type { ScenarioPolicy } from "@engine";
import { useState } from "react";
import { REORDER_NAME, reorderSummary } from "../../game/explain.ts";
import { MAX_REORDER_NUMBER, REORDER_POLICIES } from "../../game/game.ts";
import type { ReorderChange } from "../../game/types.ts";

type NumberKey = Exclude<keyof ReorderChange, "reorderingPolicy">;
/** The numbers each rule reads, in the words the Stock page uses. */
const FIELDS: Record<ScenarioPolicy["reorderingPolicy"], { key: NumberKey; label: string }[]> = {
  "Demand-Based Reorder": [{ key: "demandAccumulationSafetyStock", label: "Keep spare" }],
  "Fixed Reorder Quantity": [
    { key: "reorderPoint", label: "Order when below" },
    { key: "reorderQuantity", label: "Order this many" }
  ],
  "Maximum Quantity": [
    { key: "reorderPoint", label: "Order when below" },
    { key: "maximumInventoryQuantity", label: "Fill up to" }
  ],
  "Manual Reorder": []
};

/** What each rule does, in one sentence, for its tooltip. */
const RULE_TIP: Record<ScenarioPolicy["reorderingPolicy"], string> = {
  "Demand-Based Reorder": "Carbon orders what orders and jobs ask for, in time for the day they need it.",
  "Fixed Reorder Quantity": "When the shelf will fall below a level, Carbon orders the same amount every time.",
  "Maximum Quantity": "When the shelf will fall below a level, Carbon fills it back up to a maximum.",
  "Manual Reorder": "Carbon writes no ticket for this item, so nothing is ordered until you pick another rule."
};
const FIELD_TIP: Record<NumberKey, string> = {
  demandAccumulationSafetyStock: "Extra units kept on the shelf in case a truck is late.",
  reorderPoint: "The level that starts a new order.",
  reorderQuantity: "How many each order is for.",
  maximumInventoryQuantity: "The most the shelf should hold."
};

/**
 * How Carbon reorders one item, and the controls to change it. Closed, it is
 * one line; open, it shows the four rules and only the numbers the picked rule reads.
 */
export function ReorderRule({
  name,
  policy,
  step,
  canEdit,
  onChange
}: {
  name: string;
  policy: ScenarioPolicy;
  /** How much one press changes a number: the supplier's pack size, or 1. */
  step: number;
  canEdit: boolean;
  onChange: (change: ReorderChange) => void;
}) {
  const [open, setOpen] = useState(false);
  const summary = reorderSummary(policy);
  // A number may not go where the rule would stop working.
  const floor = (key: NumberKey) =>
    key === "reorderQuantity" ? 1 : key === "maximumInventoryQuantity" ? policy.reorderPoint + 1 : 0;
  const ceiling = (key: NumberKey) =>
    key === "reorderPoint" && policy.reorderingPolicy === "Maximum Quantity"
      ? policy.maximumInventoryQuantity - 1
      : MAX_REORDER_NUMBER;
  return (
    <div className={`reorder ${open ? "open" : ""}`}>
      <div className="reorder-line">
        <span data-tip={RULE_TIP[policy.reorderingPolicy]}>
          Reorder rule <b>{summary.charAt(0).toUpperCase() + summary.slice(1)}</b>{" "}
          <i className="info" aria-hidden="true">
            i
          </i>
        </span>
        {canEdit && (
          <button className="act" aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? "Done" : "Change"}
          </button>
        )}
      </div>
      {open && canEdit && (
        <div className="reorder-edit">
          <div className="pick wide" role="radiogroup" aria-label={`Reorder rule for ${name}`}>
            {REORDER_POLICIES.map((rule) => (
              <button
                key={rule}
                role="radio"
                aria-checked={policy.reorderingPolicy === rule}
                className={policy.reorderingPolicy === rule ? "on" : ""}
                data-tip={RULE_TIP[rule]}
                onClick={() => {
                  if (policy.reorderingPolicy !== rule) onChange({ reorderingPolicy: rule });
                }}
              >
                {REORDER_NAME[rule]}
              </button>
            ))}
          </div>
          {FIELDS[policy.reorderingPolicy].map(({ key, label }) => {
            const value = policy[key];
            const down = Math.max(floor(key), value - step);
            const up = Math.min(ceiling(key), value + step);
            return (
              <div key={key} className="prio" data-tip={FIELD_TIP[key]}>
                <span>
                  {label}{" "}
                  <i className="info" aria-hidden="true">
                    i
                  </i>
                </span>
                <button
                  aria-label={`${label}: ${down}`}
                  disabled={down === value}
                  onClick={() => onChange({ [key]: down })}
                >
                  −
                </button>
                <b className="num">{value}</b>
                <button aria-label={`${label}: ${up}`} disabled={up === value} onClick={() => onChange({ [key]: up })}>
                  +
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
