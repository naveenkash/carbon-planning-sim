// SPDX-License-Identifier: AGPL-3.0-only
import { Floor } from "../floor/Floor.tsx";
import { dayLabel, msToDay } from "../game/dates.ts";
import { STATIONS } from "../game/world.ts";
import { clockOf, signed } from "./common/format.ts";
import { Tips } from "./common/Tips.tsx";
import { COACH, Coach } from "./dialogs/Coach.tsx";
import { NewRunDialog } from "./dialogs/NewRunDialog.tsx";
import { ProductDialog } from "./dialogs/ProductDialog.tsx";
import { WordsDialog } from "./dialogs/WordsDialog.tsx";
import { ChangeDeck } from "./layout/ChangeDeck.tsx";
import { DropZone } from "./layout/DropZone.tsx";
import { StationChips } from "./layout/StationChips.tsx";
import { TopBar } from "./layout/TopBar.tsx";
import { OrdersRail } from "./plan/OrdersRail.tsx";
import { PlanRail } from "./plan/PlanRail.tsx";
import { CAST } from "./screen/constants.ts";
import { ScreenContext, useScreenState } from "./screen/screen.tsx";
import { StopClock } from "./week/StopClock.tsx";
import { Transport } from "./week/Transport.tsx";
import { WeekRail } from "./week/WeekRail.tsx";
import { WeekResult } from "./week/WeekResult.tsx";

export function App() {
  const screen = useScreenState();
  const {
    banner,
    before,
    closeGuide,
    coach,
    coachDone,
    dueNow,
    coachShown,
    setFloorReady,
    dragging,
    floor,
    floorCrew,
    guide,
    hands,
    inWarehouse,
    itemName,
    latest,
    mode,
    onBay,
    onBayClick,
    onDone,
    onTime,
    panels,
    paused,
    planning,
    playing,
    queued,
    report,
    rowOver,
    scrubbing,
    setGuide,
    setPaused,
    setStopped,
    shelf,
    shownSecond,
    slowAt,
    speed,
    state,
    status,
    stopSaid,
    stopped,
    stops,
    useStop
  } = screen;
  return (
    <ScreenContext.Provider value={screen}>
      <div
        className={`app is-${mode} ${panels ? "" : "bare"} ${dragging ? `dragging-${dragging}` : ""} ${coachShown && coach ? `coach-${coach.id}` : ""}`}
      >
        <Floor
          ref={floor}
          report={playing}
          still={report}
          queued={queued}
          stock={shelf}
          hotBay={inWarehouse ? rowOver : null}
          onBay={onBay}
          onBayClick={onBayClick}
          onReady={() => setFloorReady(true)}
          nameOf={itemName}
          restDown={state.chaos?.type === "machine-down" && !playing ? state.chaos.stationId : null}
          speed={speed}
          paused={paused || scrubbing}
          slowAt={slowAt}
          crew={floorCrew}
          cast={CAST}
          second={shownSecond}
          hands={planning ? hands : null}
          onTime={onTime}
          onDone={onDone}
        >
          {latest?.where && !(STATIONS as readonly string[]).includes(latest.where) && (
            <div key={latest.key} data-anchor={latest.where} className="pin">
              <div className={`callout ${banner?.tone ?? latest.tone}`}>
                <i />
                <span>{banner?.title ?? latest.title}</span>
                {(banner?.amount ?? 0) !== 0 && <b>{signed(banner!.amount)}</b>}
              </div>
            </div>
          )}
        </Floor>

        <StationChips />

        <DropZone />

        <TopBar />

        <OrdersRail />

        <PlanRail />

        <WeekRail />

        <ChangeDeck />

        {stopped && playing && before && status && (
          <StopClock
            weekStart={before}
            at={status.t}
            left={stops}
            clock={`${dayLabel(msToDay(status.t))} · ${clockOf(Math.floor(status.t / 900_000) * 900_000)}`}
            nameOf={itemName}
            onUse={useStop}
            onClose={() => {
              setStopped(false);
              setPaused(false);
            }}
          />
        )}
        {stopSaid && playing && !stopped && (
          <p key={stopSaid.title} className={`stop-said paper ${stopSaid.tone}`} role="status">
            <b>{stopSaid.title}</b>
            <span>{stopSaid.effect}</span>
          </p>
        )}
        <Transport />

        <p className="hint">Drag a person to another station · drag a cart onto another to go first</p>

        <WeekResult />

        {coachShown && guide !== null && (
          <Coach
            at={guide}
            ticketsLeft={dueNow.length}
            done={coachDone}
            onNext={() => setGuide(guide + 1)}
            onBack={guide > 0 && COACH[guide - 1]!.when === mode ? () => setGuide(guide - 1) : null}
            onClose={closeGuide}
          />
        )}

        <WordsDialog />
        <ProductDialog />
        <Tips />

        <NewRunDialog />
      </div>
    </ScreenContext.Provider>
  );
}
