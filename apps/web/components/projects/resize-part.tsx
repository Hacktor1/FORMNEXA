"use client";
import { useState } from "react";
import { resizePiece, type FitAxis, type Piece } from "../../lib/studio";

export function ResizePart({
  piece,
  cs,
  apply,
}: {
  piece: Piece;
  cs: boolean;
  apply: (p: Piece) => void;
}) {
  const [axis, choose] = useState<FitAxis>("width");
  const [target, set] = useState("");
  const result = resizePiece(piece, axis, Number(target));
  const field = "block w-full min-w-0 rounded border border-border bg-bg p-2";
  return (
    <details className="mt-2 rounded-lg border border-border p-3 text-sm">
      <summary className="cursor-pointer font-medium">
        {cs ? "Upravit měřítko" : "Resize part"}
      </summary>
      <p className="my-2 text-muted">
        {axis === "diameter"
          ? cs
            ? "Kruhová základna, výška zůstane stejná."
            : "Circular base, unchanged height."
          : cs
            ? "Všechny rozměry se změní ve stejném poměru. Střed základny zůstane na místě."
            : "Scale all dimensions proportionally. The base center stays fixed."}
      </p>
      <div className="grid min-w-0 grid-cols-1 gap-2">
        <label>
          {cs ? "Řídicí rozměr" : "Driving dimension"}
          <select
            value={axis}
            className={field}
            onChange={(e) => {
              choose(e.target.value as FitAxis);
              set("");
            }}
          >
            <option value="width">{cs ? "Šířka" : "Width"}</option>
            <option value="depth">{cs ? "Hloubka" : "Depth"}</option>
            <option value="height">{cs ? "Výška" : "Height"}</option>
            {piece.shape === "round" && (
              <option value="diameter">{cs ? "Průměr" : "Diameter"}</option>
            )}
          </select>
        </label>
        <label>
          {cs ? "Nový rozměr (mm)" : "Target size (mm)"}
          <input
            className={field}
            type="number"
            step="any"
            min="0.1"
            max="2000"
            value={target}
            onChange={(e) => set(e.target.value)}
          />
        </label>
        <p role="status" className="text-muted [overflow-wrap:anywhere]">
          {result
            ? [result.width, result.depth, result.height]
                .map((v) => Number(v.toFixed(4)))
                .join(" × ") + " mm"
            : target &&
              (cs
                ? "Všechny rozměry musí být 0,1 až 2000 mm."
                : "All dimensions must be 0.1 to 2000 mm.")}
        </p>
        <button
          className="rounded border border-border p-2 text-accent-strong hover:border-accent disabled:opacity-50"
          disabled={!result}
          onClick={() => result && apply(result)}
        >
          {cs ? "Použít rozměry" : "Apply size"}
        </button>
      </div>
    </details>
  );
}
