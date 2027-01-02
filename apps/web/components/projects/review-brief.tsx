"use client";

import { useState } from "react";
import type { Piece } from "../../lib/studio";

// Local-only allowlist. This component receives no account, slug, asset or project metadata.
export function ReviewBrief({ parts, cs }: { parts: Piece[]; cs: boolean }) {
  const [dimensions, setDimensions] = useState(false);
  const [placement, setPlacement] = useState(false);
  const [goal, setGoal] = useState("");
  const [active, setActive] = useState(false);
  const ready = active && (dimensions || placement);
  const text = ready
    ? [
        cs ? "FORMNEXA · Podklady ke kontrole" : "FORMNEXA · Review brief",
        cs ? "Vytvořeno lokálně bez AI." : "Prepared locally without AI.",
        goal.trim(),
        ...parts.map((p, i) =>
          [
            (cs ? "Díl " : "Part ") + (i + 1),
            dimensions &&
              (p.shape === "block"
                ? cs
                  ? "Kvádr"
                  : "Block"
                : cs
                  ? "Eliptický válec"
                  : "Elliptic cylinder"),
            dimensions &&
              (cs ? "Š × H × V " : "W × D × H ") +
                [p.width, p.depth, p.height].join(" × ") +
                " mm",
            placement &&
              "XYZ (" + [p.x, p.y, p.z].join(", ") + ") mm · Z " + p.turn + "°",
          ]
            .filter(Boolean)
            .join(" · "),
        ),
      ]
        .filter(Boolean)
        .join("\n")
    : "";
  return (
    <details
      className="mt-4 rounded-lg border border-border p-3"
      onToggle={(e) => {
        const open = e.currentTarget.open;
        setActive(open);
        if (!open) {
          setDimensions(false);
          setPlacement(false);
          setGoal("");
        }
      }}
    >
      <summary className="cursor-pointer font-medium">
        {cs ? "Podklady ke kontrole" : "Review brief"}
      </summary>
      <p className="my-3 text-muted">
        {cs
          ? "AI asistent není dostupný. Není schválen žádný poskytovatel ani model. Zde si pouze připravíte text v prohlížeči. Nic se neodesílá ani nezveřejňuje."
          : "AI assistant unavailable. No provider or model is approved. Prepare text locally in your browser. Nothing is sent or published."}
      </p>
      {active && (
        <div className="grid min-w-0 grid-cols-1 gap-3">
          <label>
            <input
              type="checkbox"
              checked={dimensions}
              onChange={(e) => setDimensions(e.target.checked)}
            />{" "}
            {cs ? "Zahrnout tvary a rozměry" : "Include shapes and dimensions"}
          </label>
          <label>
            <input
              type="checkbox"
              checked={placement}
              onChange={(e) => setPlacement(e.target.checked)}
            />{" "}
            {cs
              ? "Zahrnout pozice a otočení"
              : "Include positions and rotations"}
          </label>
          <label>
            {cs ? "Co chcete zkontrolovat?" : "What would you like reviewed?"}
            <textarea
              autoComplete="off"
              spellCheck={false}
              className="block w-full rounded border border-border bg-bg p-2"
              maxLength={500}
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
            />
          </label>
          {ready && (
            <>
              <pre className="whitespace-pre-wrap rounded bg-bg p-3 text-xs [overflow-wrap:anywhere]">
                {text}
              </pre>
              <p className="text-muted">
                {cs
                  ? "Před sdílením zkontrolujte text a práva k návrhu. Zavřením sekce se výběr i poznámka vymažou."
                  : "Review the text and your design rights before sharing. Closing this section clears your selections and note."}
              </p>
              <button
                className="rounded border border-border p-2 text-accent-strong hover:border-accent"
                onClick={() => {
                  const a = document.createElement("a");
                  a.download = "review.txt";
                  a.href = URL.createObjectURL(
                    new Blob([text], { type: "text/plain;charset=utf-8" }),
                  );
                  a.click();
                  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
                }}
              >
                {cs ? "Uložit podklady TXT" : "Save brief TXT"}
              </button>
            </>
          )}
        </div>
      )}
    </details>
  );
}
