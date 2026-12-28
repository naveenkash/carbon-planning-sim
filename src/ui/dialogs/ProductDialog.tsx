// SPDX-License-Identifier: AGPL-3.0-only
import { SHIPPING_DAYS } from "../../game/stock.ts";
import { SELLABLE } from "../../game/world.ts";
import { away } from "../common/away.ts";
import { BikeDrawing } from "../common/BikeDrawing.tsx";
import { hours, money } from "../common/format.ts";
import { Days, Hours, Qty } from "../common/Value.tsx";
import { useScreen } from "../screen/screen.tsx";
import { ProductRow } from "./ProductRow.tsx";

export function ProductDialog() {
  const { itemName, page, productOpen, setProductOpen, setShownProduct, shownProduct } = useScreen();
  return (
    <div className={`scrim ${productOpen ? "open" : ""}`} {...away(!productOpen)} onClick={() => setProductOpen(false)}>
      {page && (
        <div
          className="ask product paper"
          role="dialog"
          aria-label={`Product page: ${page.name}`}
          onClick={(event) => event.stopPropagation()}
        >
          <header>
            <div>
              <small>Product</small>
              <h1>{page.name}</h1>
            </div>
            <div className="tabs" role="tablist" aria-label="Products">
              {SELLABLE.map((id) => (
                <button
                  key={id}
                  role="tab"
                  aria-selected={shownProduct === id}
                  className={shownProduct === id ? "on" : ""}
                  onClick={() => setShownProduct(id)}
                >
                  {itemName(id)}
                </button>
              ))}
            </div>
          </header>
          <div className="product-body" key={page.itemId}>
            <section className="product-left">
              <BikeDrawing cargo={page.itemId === "cargo-bike"} />
              <dl className="facts">
                <div data-tip="The list price of one. A customer who wants it sooner pays more, and a late day takes 10% off.">
                  <dt>
                    Sells for{" "}
                    <i className="info" aria-hidden="true">
                      i
                    </i>
                  </dt>
                  <dd className="num">{money(page.price)}</dd>
                </div>
                <div data-tip="The parts you buy for one: the made parts are opened up into what they are made of">
                  <dt>
                    Bought parts{" "}
                    <i className="info" aria-hidden="true">
                      i
                    </i>
                  </dt>
                  <dd className="num">{money(page.boughtCost)}</dd>
                </div>
                <div data-tip="Hours of work in one, the made parts included. Setup is extra, once for each job.">
                  <dt>
                    Work in one{" "}
                    <i className="info" aria-hidden="true">
                      i
                    </i>
                  </dt>
                  <dd className="num">
                    <Hours value={page.workHours} />
                  </dd>
                </div>
                <div data-tip="The time of every item, added up">
                  <dt>
                    Total lead time{" "}
                    <i className="info" aria-hidden="true">
                      i
                    </i>
                  </dt>
                  <dd className="num">
                    <Days value={page.boughtDays + SHIPPING_DAYS} /> <i>+</i> <Hours value={page.workHours} />
                  </dd>
                </div>
              </dl>
              <h2>Hours at each station, for one</h2>
              <ul className="bars">
                {page.byStation.map((entry) => {
                  const most = Math.max(...page.byStation.map((other) => other.hours));
                  return (
                    <li key={entry.station} className={entry.hours === most ? "most" : ""}>
                      <span>{entry.station}</span>
                      <i>
                        <b style={{ transform: `scaleX(${entry.hours / most})` }} />
                      </i>
                      <span className="num">
                        <Hours value={entry.hours} />
                      </span>
                    </li>
                  );
                })}
              </ul>
              <p className="note">
                The station with the most hours fills first. Plus {hours(page.setupHours)} of setup at the Paint Booth,
                once for each job that is painted.
              </p>
            </section>
            <section className="product-right">
              <h2>What goes into one</h2>
              <p className="note">
                The bill of material, opened up level by level. Under each made part are its steps in order, each with
                its station: the bill of process.
              </p>
              <ul className="tree">
                <ProductRow node={page.tree} depth={0} />
              </ul>
            </section>
            <section className="product-wide">
              <h2>Time for each item, for one {page.name.toLowerCase()}</h2>
              <table className="times">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>How you get it</th>
                    <th>Time</th>
                  </tr>
                </thead>
                <tbody>
                  {page.times.map((entry) => (
                    <tr key={entry.itemId}>
                      <td>
                        <Qty n={entry.quantity} name={entry.name} />
                      </td>
                      <td>{entry.source === "Buy" ? "Bought: wait for delivery" : "Made here: hours of work"}</td>
                      <td className="num">
                        {entry.source === "Buy" ? <Days value={entry.days} /> : <Hours value={entry.hours} />}
                      </td>
                    </tr>
                  ))}
                  <tr>
                    <td>Shipping</td>
                    <td>Leaves the day the bikes are ready</td>
                    <td className="num">
                      {SHIPPING_DAYS === 0 ? <span className="same">Same day</span> : <Days value={SHIPPING_DAYS} />}
                    </td>
                  </tr>
                </tbody>
                <tfoot>
                  <tr>
                    <th colSpan={2}>Total lead time</th>
                    <td className="num">
                      <Days value={page.boughtDays + SHIPPING_DAYS} /> <i>+</i> <Hours value={page.workHours} />
                    </td>
                  </tr>
                </tfoot>
              </table>
            </section>
          </div>
          <div className="actions">
            <button className="btn big" onClick={() => setProductOpen(false)}>
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
