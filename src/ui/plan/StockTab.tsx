// SPDX-License-Identifier: AGPL-3.0-only
import { dayLabel } from "../../game/dates.ts";
import { type SellableId } from "../../game/world.ts";
import { STOCK_GROUPS } from "../screen/constants.ts";
import { useScreen } from "../screen/screen.tsx";
import { ReorderRule } from "./ReorderRule.tsx";

export function StockTab() {
  const { bayOver, openProduct, planning, play, setPlanTab, setPointItem, setRowOver, stock, today } = useScreen();
  return (
    <>
      <h2 className="sec" data-tip="Point at a row to find its bay on the floor.">
        <span>
          On the shelf{" "}
          <i className="info" aria-hidden="true">
            i
          </i>
        </span>{" "}
        <b>{dayLabel(today)}</b>
      </h2>
      <div className="inv-cols" aria-hidden="true">
        <span />
        <span>On shelf</span>
        <span>On the way</span>
        <span>Already promised</span>
      </div>
      {STOCK_GROUPS.map(([group, label]) => (
        <section key={group} className="inv-group">
          <h3>{label}</h3>
          {stock
            .filter((line) => line.group === group)
            .map((line) => (
              <article
                key={line.itemId}
                className={`inv ${line.short > 0 ? "short" : line.suggested > 0 ? "wanted" : ""} ${bayOver === line.itemId ? "hot" : ""}`}
                data-bay={line.itemId}
                onMouseEnter={() => setRowOver(line.itemId)}
                onMouseLeave={() => setRowOver(null)}
              >
                <div className="inv-nums">
                  <b>{line.name}</b>
                  <span className="num" aria-label={`${line.onHand} on the shelf`}>
                    {line.onHand}
                  </span>
                  <span className="num" aria-label={`${line.coming} on the way`}>
                    {line.coming}
                  </span>
                  <span className="num" aria-label={`${line.needed} already promised`}>
                    {line.needed}
                  </span>
                </div>
                {(line.short > 0 || line.suggested > 0) && (
                  <div className="inv-do">
                    {line.short > 0 && <span className="pill">{line.short} short</span>}
                    {line.suggested > 0 && (
                      <button
                        className="btn quiet"
                        onClick={() => {
                          setPlanTab("materials");
                          setPointItem(line.itemId);
                        }}
                      >
                        {group === "buy" ? "Buy" : "Make"} {line.suggested} · show ticket
                      </button>
                    )}
                  </div>
                )}
                {group === "buy" && (
                  <p
                    className="inv-facts"
                    data-tip="What the supplier sets: how long a delivery takes, the pack size and the smallest order."
                  >
                    {[
                      `${line.leadTimeDays} days to arrive`,
                      line.orderMultiple > 1 ? `packs of ${line.orderMultiple}` : null,
                      line.minimumOrder > 1 ? `at least ${line.minimumOrder}` : null
                    ]
                      .filter(Boolean)
                      .join(" · ")}{" "}
                    <i className="info" aria-hidden="true">
                      i
                    </i>
                  </p>
                )}
                {group !== "sell" && (
                  <ReorderRule
                    name={line.name}
                    policy={line.policy}
                    step={Math.max(1, line.orderMultiple)}
                    canEdit={planning}
                    onChange={(change) => play({ type: "policy", itemId: line.itemId, change })}
                  />
                )}
                {group === "sell" && (
                  <button
                    className="act"
                    data-tip="Its parts, its stations and how long one takes"
                    onClick={() => openProduct(line.itemId as SellableId)}
                  >
                    What it is made of
                  </button>
                )}
              </article>
            ))}
        </section>
      ))}
    </>
  );
}
