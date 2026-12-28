// SPDX-License-Identifier: AGPL-3.0-only
import { useCallback, useEffect, useRef, useState } from "react";
import { customerCard, moodOf, says, type CustomerEvent } from "../../game/customers.ts";
import { dayLabel } from "../../game/dates.ts";
import { sound } from "../../sound/sound.ts";
import { CustomerCall } from "../week/Customers.tsx";
import type { Game } from "./useGame.ts";
import type { PlanData } from "./usePlanData.ts";

/** A customer on the phone: one line, said once. */
export function useCustomerCalls(game: Game, data: PlanData) {
  const { planning, state } = game;
  const { itemName } = data;
  /** A customer on the phone: one line, said once. */
  const [call, setCall] = useState<{ key: string; name: string; line: string; tone: "good" | "bad" | "plain" } | null>(
    null
  );
  const ring = useCallback((name: string, event: CustomerEvent, detail: Parameters<typeof says>[2], key: string) => {
    setCall({
      key,
      name,
      line: says(name, event, detail),
      tone: event === "shipped" ? "good" : event === "order" ? "plain" : "bad"
    });
    sound.play("bell");
  }, []);
  // A new week opens with a call from whoever just ordered.
  const called = useRef("");
  useEffect(() => {
    if (!planning) return;
    const fresh = state.orders.find((order) => state.newOrderIds.includes(order.id));
    const key = `${state.seed}:${state.week}`;
    if (!fresh || called.current === key) return;
    called.current = key;
    ring(
      fresh.customer,
      "order",
      { quantity: fresh.quantity, item: itemName(fresh.itemId), day: dayLabel(fresh.promisedDate) },
      `${fresh.id}:new`
    );
  }, [planning, state.week, state.seed]);
  const callCard = call && (
    <CustomerCall
      key={call.key}
      card={customerCard(call.name)}
      mood={moodOf(state, call.name)}
      line={call.line}
      tone={call.tone}
      onDone={() => setCall((current) => (current?.key === call.key ? null : current))}
    />
  );

  return { callCard, ring, setCall };
}

export type CustomerCalls = ReturnType<typeof useCustomerCalls>;
