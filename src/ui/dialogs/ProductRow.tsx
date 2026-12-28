// SPDX-License-Identifier: AGPL-3.0-only
import { type ProductNode } from "../../game/stock.ts";
import { Days, Hours, Qty } from "../common/Value.tsx";

/** One item of a product's tree, with its stations when the shop makes it, then its own parts. */
export function ProductRow({ node, depth }: { node: ProductNode; depth: number }) {
  return (
    <>
      <li className={`node ${node.source === "Make" ? "made" : "bought"}`} style={{ paddingLeft: 10 + depth * 18 }}>
        <div className="node-line">
          <b>{depth > 0 ? <Qty n={node.quantity} name={node.name} /> : node.name}</b>
          <span className={`kind ${node.source === "Make" ? "make" : ""}`}>
            {node.source === "Make" ? "MADE HERE" : "BOUGHT"}
          </span>
          <span className="have num" data-tip="On the shelf now">
            have {node.onHand}
          </span>
        </div>
        {node.source === "Make" ? (
          <ol className="route">
            {node.steps.map((step) => (
              <li key={step.name}>
                <b>{step.name}</b>
                <small>
                  at the <strong>{step.station}</strong>
                </small>
                <span className="num">
                  <Hours value={step.hoursEach} />
                  {step.setupHours > 0 && (
                    <>
                      {" + "}
                      <Hours value={step.setupHours} /> setup
                    </>
                  )}
                </span>
              </li>
            ))}
          </ol>
        ) : null}
        {node.source === "Buy" && (
          <p className="lead">
            Arrives <Days value={node.leadTimeDays} /> after you order it
          </p>
        )}
      </li>
      {node.children.map((child) => (
        <ProductRow key={child.itemId} node={child} depth={depth + 1} />
      ))}
    </>
  );
}
