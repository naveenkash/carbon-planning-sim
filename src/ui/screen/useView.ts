// SPDX-License-Identifier: AGPL-3.0-only
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { BayStock } from "../../floor/bays.ts";
import { jobIdsForItem } from "../../game/pegging.ts";
import { product } from "../../game/stock.ts";
import { SELLABLE, type PersonId, type SellableId, type StationId } from "../../game/world.ts";
import { sound } from "../../sound/sound.ts";
import { Dragging } from "./trail.ts";
import type { Game } from "./useGame.ts";
import type { PlanData } from "./usePlanData.ts";

/** What is open, picked or pointed at on the screen. None of it is part of the game. */
export function useView(game: Game, data: PlanData) {
  const { floor, planning, state, trail } = game;
  const { stock } = data;
  const [dragging, setDragging] = useState<Dragging>(null);
  const [dragOver, setDragOver] = useState<string | null>(null);
  const [panels, setPanels] = useState(true);
  // The question on screen before a run is given up: back to week 1 of this shop, or a new shop.
  const [asking, setAsking] = useState<false | "reset" | "new">(false);
  const [words, setWords] = useState(false);
  // False while the floor's models load: nothing that asks the player to act shows over the loading screen.
  const [floorReady, setFloorReady] = useState(false);
  /** The station an overtime token is being dragged over on the floor. */
  const shiftOver = useRef<string | null>(null);
  // The product page stays on its last product while it eases out.
  const [shownProduct, setShownProduct] = useState<SellableId>("city-bike");
  const [productOpen, setProductOpen] = useState(false);
  const openProduct = (id: SellableId) => {
    setShownProduct(id);
    setProductOpen(true);
  };
  // The station whose hours are being chosen, and the step of the first-run guide.
  const [menu, setMenu] = useState<StationId | null>(null);
  // The Plan panel has one page for each of Carbon's planning screens.
  const [planTab, setPlanTab] = useState<"materials" | "stock" | "jobs" | "people" | "planner">("materials");
  /** The job whose deadline controls are open. */
  const [jobOpen, setJobOpen] = useState<string | null>(null);
  const [picked, setPicked] = useState<{ personId: PersonId; day: number } | null>(null);
  const [wholeWeek, setWholeWeek] = useState(false);
  /** The change panel lists a few effects and keeps the rest behind a button, so it does not cover the floor. */
  const [allEffects, setAllEffects] = useState(false);
  /** False while the player has folded the change panel down to its top row, to see more of the floor. */
  const [logOpen, setLogOpen] = useState(true);
  useEffect(() => setAllEffects(false), [trail.at]);
  const [muted, setMuted] = useState(sound.muted);
  // A browser lets a page make sound only after the player has touched it.
  useEffect(() => {
    const unlock = () => sound.unlock();
    window.addEventListener("pointerdown", unlock);
    window.addEventListener("keydown", unlock);
    return () => {
      window.removeEventListener("pointerdown", unlock);
      window.removeEventListener("keydown", unlock);
    };
  }, []);
  /** Counts clicks on the empty spare bay; each one opens the second machine's choices. */
  const [spareAsk, setSpareAsk] = useState(0);
  const wasInWarehouse = useRef(false);
  const page = useMemo(() => product(state, shownProduct), [state, shownProduct]);
  // The warehouse holds what the plan starts the week with; while a week plays, carts use that floor.
  const shelf = useMemo(
    () =>
      planning
        ? stock.map((line): BayStock => ({
            itemId: line.itemId,
            onHand: line.onHand,
            tone: line.short > 0 ? "short" : line.suggested > 0 ? "wanted" : "ok"
          }))
        : null,
    [planning, stock]
  );
  const inWarehouse = planning && planTab === "stock";
  // The bay under the pointer and its row on the Stock page light up together, whichever is pointed at.
  const [bayOver, setBayOver] = useState<string | null>(null);
  // The item whose tickets the Stock page sent the player to: they are ringed for a moment.
  const [pointItem, setPointItem] = useState<string | null>(null);
  const [linked, setLinked] = useState<{ orders: string[]; ticket: string | null; itemId?: string } | null>(null);
  /** The jobs that make what the order under the pointer is for. */
  const linkedJobs = useMemo(() => (linked?.itemId ? jobIdsForItem(state, linked.itemId) : []), [linked, state]);
  const [jobDrag, setJobDrag] = useState<string | null>(null);
  const [jobOver, setJobOver] = useState<string | null>(null);
  /** The day of the crew plan a clicked day bar points at, for a moment. */
  const [dayHot, setDayHot] = useState<{ place: string; day: number } | null>(null);
  useEffect(() => {
    if (!dayHot) return;
    const timer = setTimeout(() => setDayHot(null), 2400);
    return () => clearTimeout(timer);
  }, [dayHot]);
  useEffect(() => {
    if (!pointItem) return;
    document.querySelector(".ticket.point")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    const timer = window.setTimeout(() => setPointItem(null), 4000);
    return () => window.clearTimeout(timer);
  }, [pointItem]);
  const [rowOver, setRowOver] = useState<string | null>(null);
  const onBay = useCallback((itemId: string | null) => setBayOver(itemId), []);
  const onBayClick = useCallback((itemId: string) => {
    setPlanTab("stock");
    if ((SELLABLE as readonly string[]).includes(itemId)) openProduct(itemId as SellableId);
  }, []);
  useEffect(() => {
    if (bayOver && inWarehouse)
      document.querySelector(`[data-bay="${bayOver}"]`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [bayOver, inWarehouse]);
  useEffect(() => {
    // Opening Stock walks the camera to the warehouse; leaving it gives the whole floor back.
    if (inWarehouse) floor.current?.warehouse();
    else if (wasInWarehouse.current) floor.current?.home();
    wasInWarehouse.current = inWarehouse;
  }, [inWarehouse]);

  return {
    allEffects,
    logOpen,
    asking,
    bayOver,
    dayHot,
    dragOver,
    dragging,
    inWarehouse,
    jobDrag,
    jobOpen,
    jobOver,
    linked,
    linkedJobs,
    menu,
    muted,
    onBay,
    onBayClick,
    openProduct,
    page,
    panels,
    picked,
    planTab,
    pointItem,
    productOpen,
    rowOver,
    setAllEffects,
    setAsking,
    setDayHot,
    setDragOver,
    setDragging,
    setJobDrag,
    setJobOpen,
    setJobOver,
    setLinked,
    setMenu,
    setMuted,
    setLogOpen,
    setPanels,
    setPicked,
    setPlanTab,
    setPointItem,
    setProductOpen,
    setRowOver,
    setShownProduct,
    setSpareAsk,
    setWholeWeek,
    setWords,
    floorReady,
    setFloorReady,
    shelf,
    shiftOver,
    shownProduct,
    spareAsk,
    wholeWeek,
    words
  };
}

export type View = ReturnType<typeof useView>;
