// SPDX-License-Identifier: AGPL-3.0-only
import { dayLabel } from "../../game/dates.ts";
import { whyOrdered } from "../../game/explain.ts";
import { orderIdsOf } from "../../game/pegging.ts";
import { ticketParts } from "../../game/stock.ts";
import { count, plural } from "../../game/words.ts";
import { IconGrip } from "../common/icons.tsx";
import { Qty } from "../common/Value.tsx";
import { useScreen } from "../screen/screen.tsx";

export function TicketsTab() {
  const {
    coachId,
    drag,
    dueNow,
    firstBuy,
    firstMake,
    itemName,
    lastDay,
    linked,
    pegs,
    plan,
    planning,
    play,
    pointItem,
    setLinked,
    shown,
    state,
    stock,
    suggestions,
    today
  } = useScreen();
  return (
    <>
      <h2 className="sec">
        To make and buy <b>{dueNow.length} this week</b>
      </h2>
      {state.week === 0 && (
        <p className="sec-note">
          Carbon’s planner suggests these. Nothing is made or bought until you press the button.
        </p>
      )}
      {suggestions.length === 0 && <p className="empty">Nothing to make or buy right now.</p>}
      {shown.map((order) => {
        const overdue = order.releaseDate < today;
        const due = order.releaseDate <= lastDay;
        const parts = due && order.type === "Make" ? ticketParts(state, order) : [];
        const short = parts.some((part) => part.onHand < part.needed);
        // Who it is for and what it uses stay folded away, so a card is its name, its button and its date.
        const hasMore = (pegs.get(order.id) ?? []).length > 0 || parts.length > 0 || (due && order.type === "Buy");
        return (
          <article
            key={order.id}
            onPointerEnter={() => setLinked({ orders: orderIdsOf(pegs.get(order.id) ?? []), ticket: order.id })}
            onPointerLeave={() => setLinked(null)}
            className={`ticket ${due ? "due" : "later"} ${due && pointItem === order.itemId ? "point" : ""} ${
              linked && linked.ticket === null && orderIdsOf(pegs.get(order.id) ?? []).includes(linked.orders[0]!)
                ? "linked"
                : ""
            } ${
              (coachId === "start-job" && order.id === firstMake) ||
              (coachId === "order-parts" && order.id === firstBuy)
                ? "coach-target"
                : ""
            }`}
            data-tip={(() => {
              const item = plan.items.find((entry) => entry.itemId === order.itemId);
              const stocked = state.scenario.items.find((entry) => entry.id === order.itemId);
              const have = stocked && { onHand: stocked.onHand, made: stocked.replenishment === "Make" };
              return `Why: ${item ? whyOrdered(item, order, have).replace("By then", `by ${dayLabel(order.dueDate)}`) : "it keeps enough on the shelf."}`;
            })()}
            {...(planning ? drag("release", order.id) : {})}
          >
            <span className="grip">
              <IconGrip />
            </span>
            <div className="line">
              <b>
                <span className={`kind ${order.type === "Make" ? "make" : ""}`}>
                  {order.type === "Make" ? "MAKE" : "BUY"}
                </span>
                <Qty n={order.quantity} name={itemName(order.itemId)} />
              </b>
              {planning && (
                <button
                  className="btn"
                  data-tip={
                    order.type === "Make" ? "Start this job on the floor" : "Order these parts from the supplier"
                  }
                  onClick={() => play({ type: "release", plannedOrderId: order.id })}
                >
                  {order.type === "Make" ? "Start job" : "Order parts"}
                </button>
              )}
            </div>
            {/* One date a ticket: the day to act while it waits, the day it is needed once it is time. */}
            <span
              className="meta"
              data-tip={
                due
                  ? undefined
                  : `${order.type === "Make" ? "It must be finished by" : "It must arrive by"} ${dayLabel(order.dueDate)}.`
              }
            >
              <strong>
                {overdue ? "Late: do it now" : due ? "Do it now" : `Not yet: from ${dayLabel(order.releaseDate)}`}
              </strong>
              {due && `${order.type === "Make" ? "Finish it by" : "It must arrive by"} ${dayLabel(order.dueDate)}`}
            </span>
            {hasMore && (
              <details className="more">
                <summary>
                  Details
                  {short && <em>Short of parts</em>}
                </summary>
                {(() => {
                  const sources = pegs.get(order.id) ?? [];
                  if (sources.length === 0) return null;
                  const customers = (ids: string[]) =>
                    [
                      ...new Set(ids.map((id) => state.orders.find((card) => card.id === id)?.customer).filter(Boolean))
                    ].join(", ");
                  // A customer with two orders behind one ticket is named once, with the count.
                  const ordersOf = new Map<string, number>();
                  for (const source of sources)
                    if (source.type === "order")
                      ordersOf.set(source.customer, (ordersOf.get(source.customer) ?? 0) + 1);
                  const named = new Set<string>();
                  const first = (customer: string) => !named.has(customer) && named.add(customer) !== undefined;
                  const said = sources
                    .filter((source) => source.type !== "order" || first(source.customer))
                    .map((source) =>
                      source.type === "order"
                        ? ordersOf.get(source.customer)! > 1
                          ? `${source.customer}’s ${ordersOf.get(source.customer)} orders`
                          : `${source.customer}’s order`
                        : source.type === "forecast"
                          ? "expected sales"
                          : source.type === "job"
                            ? source.jobId
                            : source.type === "ticket"
                              ? `the ticket for ${count(source.makes, itemName(source.itemId))}${source.orderIds.length > 0 ? ` (${customers(source.orderIds)})` : ""}`
                              : `${Math.round(source.quantity)} spare`
                    );
                  // One line: the first three, then how many more.
                  const spare = sources.some((source) => source.type === "extra") ? said.pop()! : null;
                  const head = said.slice(0, 3);
                  return (
                    <span className="for">
                      For <b>{head.join(", ")}</b>
                      {said.length > head.length && ` and ${said.length - head.length} more`}
                      {spare && (said.length > 0 ? `, plus ${spare}` : spare)}
                    </span>
                  );
                })()}
                {due &&
                  (() => {
                    if (order.type === "Buy") {
                      const line = stock.find((entry) => entry.itemId === order.itemId);
                      return line ? (
                        <span className="uses" data-tip="Open the Stock page to see every item">
                          You have <b className="num">{line.onHand}</b>, with <b className="num">{line.coming}</b> on
                          the way.
                        </span>
                      ) : null;
                    }
                    return parts.length > 0 ? (
                      <span className="uses" data-tip="The parts this job uses">
                        Uses{" "}
                        {parts.map((part, index) => (
                          <span key={part.itemId} className={part.onHand < part.needed ? "lack" : ""}>
                            <b className="num">{part.needed}</b> {plural(part.name, part.needed)} (have {part.onHand})
                            {index < parts.length - 1 && ","}
                          </span>
                        ))}
                      </span>
                    ) : null;
                  })()}
              </details>
            )}
          </article>
        );
      })}
      {suggestions.length > shown.length && (
        <p className="empty">and {suggestions.length - shown.length} more for later weeks</p>
      )}
    </>
  );
}
