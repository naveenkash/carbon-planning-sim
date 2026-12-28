// SPDX-License-Identifier: AGPL-3.0-only
import { customerCard, moodOf } from "../../game/customers.ts";
import { addDays, dayLabel, daysBetween } from "../../game/dates.ts";
import { EXPEDITE_FEE } from "../../game/economy.ts";
import { daysAway } from "../../game/words.ts";
import { away } from "../common/away.ts";
import { money } from "../common/format.ts";
import { Qty } from "../common/Value.tsx";
import { useScreen } from "../screen/screen.tsx";
import { CustomerFace, Mood } from "../week/Customers.tsx";

export function OrdersRail() {
  const {
    callCard,
    glow,
    itemName,
    lastDay,
    linked,
    mode,
    panels,
    planning,
    play,
    setLinked,
    state,
    ticketsOf,
    today
  } = useScreen();
  return (
    <aside className="rail left paper" {...away(mode !== "plan" || !panels)}>
      {mode === "plan" && callCard}
      <div className="rail-head">
        <h1>Orders</h1>
      </div>
      <div className="rail-body">
        <h2 className="sec" data-tip="Ship by the due day for the full price. Each late day costs 10%.">
          <span>
            Customer orders{" "}
            <i className="info" aria-hidden="true">
              i
            </i>
          </span>{" "}
          <b>{state.orders.length}</b>
        </h2>
        {state.orders.length === 0 && <p className="empty">No open orders.</p>}
        {[...state.orders]
          .sort((a, b) => a.promisedDate.localeCompare(b.promisedDate))
          .map((order) => {
            const late = daysBetween(order.promisedDate, today);
            const left = daysBetween(today, order.promisedDate);
            const isNew = state.newOrderIds.includes(order.id);
            const soon = order.promisedDate <= lastDay;
            return (
              <article
                key={order.id}
                className={`row ${late > 0 ? "overdue" : soon ? "soon" : ""} ${glow(order.id)} ${linked?.orders.includes(order.id) ? "linked" : ""}`}
                onPointerEnter={() => setLinked({ orders: [order.id], ticket: null, itemId: order.itemId })}
                onPointerLeave={() => setLinked(null)}
              >
                <div className="line">
                  <b className="who-orders">
                    <CustomerFace card={customerCard(order.customer)} mood={moodOf(state, order.customer)} size={24} />
                    {order.customer}
                    {isNew && <span className="tag">NEW</span>}
                  </b>
                  <span className="num">{money(order.payout)}</span>
                </div>
                <div className="line">
                  <span className="sub trust">
                    <span>
                      <Qty n={order.quantity} name={itemName(order.itemId)} />
                    </span>
                    <span className="trust-dots">
                      <small>Trust</small>
                      <Mood card={customerCard(order.customer)} mood={moodOf(state, order.customer)} />
                    </span>
                  </span>
                  <span className="meta">
                    {late > 0 ? (
                      `${late} ${late === 1 ? "day" : "days"} late`
                    ) : (
                      <>
                        Due {dayLabel(order.promisedDate)} <i className="away">{daysAway(left)}</i>
                      </>
                    )}
                  </span>
                </div>
                {planning &&
                  (() => {
                    const count = ticketsOf(order.id).length;
                    return (
                      <span className="needs">
                        {count === 0
                          ? "Nothing more to start for this order"
                          : `${count} ${count === 1 ? "ticket is" : "tickets are"} for this order`}
                      </span>
                    );
                  })()}
                {isNew && planning && (
                  <div className="line">
                    <span />
                    <button
                      className="act"
                      data-tip="Turn this order down. You lose a little goodwill, but an order you cannot ship on time costs more."
                      onClick={() => play({ type: "decline", orderId: order.id })}
                    >
                      Decline
                    </button>
                  </div>
                )}
              </article>
            );
          })}

        <h2 className="sec">
          Trucks on the way <b>{state.scenario.purchaseOrders.length}</b>
        </h2>
        {state.scenario.purchaseOrders.length === 0 && <p className="empty">Nothing on order.</p>}
        {state.scenario.purchaseOrders.map((po) => {
          const pulled = state.expeditedThisWeek[po.id] !== undefined;
          // Where the supplier can bring the truck in to: a week sooner, but not before tomorrow.
          const tomorrow = addDays(today, 1);
          const weekSooner = addDays(po.dueDate, -7);
          const sooner = weekSooner < tomorrow ? tomorrow : weekSooner;
          const canPull = sooner < po.dueDate && !state.expeditedEver.includes(po.id);
          return (
            <article key={po.id} className={`row ${po.dueDate <= lastDay ? "soon" : ""} ${glow(po.id)}`}>
              <div className="line">
                <b>
                  <Qty n={po.quantity} name={itemName(po.itemId)} />
                </b>
                <span className="id">{po.id}</span>
              </div>
              <div className="line">
                <span className="meta">Arrives {dayLabel(po.dueDate)}</span>
                {planning && pulled && (
                  <button
                    className="act"
                    data-tip={`Put this truck back to ${dayLabel(state.expeditedThisWeek[po.id]!)} and get the ${money(EXPEDITE_FEE)} back`}
                    onClick={() => play({ type: "expedite", poId: po.id })}
                  >
                    Undo: back to {dayLabel(state.expeditedThisWeek[po.id]!).slice(4)}
                  </button>
                )}
                {planning && !pulled && canPull && (
                  <button
                    className="act"
                    data-tip={`Pay the supplier ${money(EXPEDITE_FEE)} to deliver on ${dayLabel(sooner)} instead of ${dayLabel(po.dueDate)}. Do it when a job needs these parts sooner. Works once for each order.`}
                    onClick={() => play({ type: "expedite", poId: po.id })}
                  >
                    Deliver sooner · {money(EXPEDITE_FEE)}
                  </button>
                )}
                {planning && !pulled && !canPull && (
                  <span className="meta" data-tip="The supplier cannot deliver this order any sooner.">
                    Cannot come sooner{" "}
                    <i className="info" aria-hidden="true">
                      i
                    </i>
                  </span>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </aside>
  );
}
