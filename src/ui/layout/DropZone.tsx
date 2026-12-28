// SPDX-License-Identifier: AGPL-3.0-only
import { useScreen } from "../screen/screen.tsx";

export function DropZone() {
  const { dragOver, dragging, floor, onDrop, setDragOver, shiftOver } = useScreen();
  return (
    <div
      className={`dropzone ${dragOver === "floor" ? "over" : ""}`}
      onDragOver={(event) => {
        event.preventDefault();
        setDragOver("floor");
        // A shift shows which station it would land on: rings go out from the one under the pointer.
        if (dragging !== "shift") return;
        const under = floor.current?.stationAt(event.clientX, event.clientY) ?? null;
        if (under !== shiftOver.current) {
          shiftOver.current = under;
          if (under) floor.current?.ping(under);
        }
      }}
      onDragLeave={() => setDragOver(null)}
      onDrop={(event) => onDrop(event, "floor")}
    >
      <span>{dragging === "shift" ? "Drop it on a station" : "Drop here to start it"}</span>
    </div>
  );
}
