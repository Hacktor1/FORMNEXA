"use client";
import { useState } from "react";
import {
  mesh,
  normal,
  stl,
  validPart,
  type Part,
  type Point,
} from "../../lib/studio";
import { Icon } from "../ui/icon";
const initial: Part = { shape: "block", width: 40, depth: 25, height: 10 };
function Preview({
  part,
  angle,
  label,
}: {
  part: Part;
  angle: number;
  label: string;
}) {
  const t = (angle * Math.PI) / 180,
    s = Math.sin(t),
    c = Math.cos(t),
    scale = 170 / Math.hypot(part.width, part.depth, part.height);
  function project([x, y, z]: Point) {
    return [
      160 + (x * c - y * s) * scale,
      100 +
        ((x * s + y * c) * 0.5 - (z - part.height / 2) * Math.sqrt(0.75)) *
          scale,
    ].join(",");
  }
  return (
    <svg
      viewBox="0 0 320 200"
      role="img"
      aria-label={label}
      className="w-full rounded-lg border border-border bg-bg"
    >
      {Array.from({ length: 15 }, (_, i) => (
        <path
          key={i}
          d={"M" + i * 25 + " 0v200 M0 " + i * 25 + "h320"}
          stroke="#171C22"
        />
      ))}
      {mesh(part).map((face, i) => {
        const [x, y, z] = normal(face);
        if (z * 0.5 - (x * s + y * c) * Math.sqrt(0.75) <= 0) return null;
        const fill =
          "hsl(212 57% " + (50 + 22 * z + 14 * (x * c - y * s)) + "%)";
        return (
          <polygon
            key={i}
            points={face.map(project).join(" ")}
            fill={fill}
            stroke={fill}
            strokeWidth={0.6}
          />
        );
      })}
    </svg>
  );
}
function download(name: string, data: Blob) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(data);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
export function PartStudio({ slug, locale }: { slug: string; locale: string }) {
  const cs = locale === "cs";
  const [part, set] = useState(initial),
    [angle, rotate] = useState(30),
    [message, notify] = useState("");
  const field =
    "block w-full min-w-0 rounded-md border border-border bg-surface-2 p-2";
  const button =
    "rounded-md border border-border px-3 py-2 motion-safe:transition-colors hover:border-accent disabled:opacity-50";
  const ok = validPart(part);
  function edit(p: Part) {
    set(p);
    notify("");
  }
  async function open(file: File) {
    try {
      if (file.size > 2048) throw Error();
      const { shape, width, height, depth } = JSON.parse(await file.text());
      const p = { shape, width, height, depth };
      if (!validPart(p)) throw Error();
      edit(p);
      notify(cs ? "Díl načten." : "Part loaded.");
    } catch {
      notify(cs ? "Neplatný soubor dílu." : "Invalid part file.");
    }
  }
  return (
    <details className="my-4 min-w-0 rounded-xl border border-border bg-surface p-4 text-sm">
      <summary className="cursor-pointer font-semibold">
        <Icon name="grid" className="mr-2 inline size-4 text-accent-strong" />
        3D Studio · {cs ? "Samostatný díl" : "Single part"}
      </summary>
      <p className="my-3 text-muted">
        {cs
          ? "Pracujete lokálně. Před odchodem uložte díl do JSON. Pro vydání nahrajte STL mezi soubory projektu."
          : "Work stays local. Save the part as JSON before leaving. To release it, upload the STL in project files."}
      </p>
      <div className="grid min-w-0 grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          {ok ? (
            <Preview
              part={part}
              angle={angle}
              label={cs ? "Náhled dílu" : "Part preview"}
            />
          ) : (
            <p role="alert">
              {cs
                ? "Zadejte rozměry 0,1 až 2000 mm."
                : "Enter dimensions from 0.1 to 2000 mm."}
            </p>
          )}
          <label className="mt-2 block">
            {cs ? "Otočení pohledu" : "View rotation"} · {angle}°
            <input
              type="range"
              className="block w-full accent-accent"
              min={0}
              max={360}
              value={angle}
              onChange={(e) => rotate(+e.target.value)}
            />
          </label>
        </div>
        <div className="grid min-w-0 grid-cols-1 gap-2">
          <label>
            {cs ? "Tvar dílu" : "Part shape"}
            <select
              className={field}
              value={part.shape}
              onChange={(e) =>
                edit({ ...part, shape: e.target.value as Part["shape"] })
              }
            >
              <option value="block">{cs ? "Kvádr" : "Block"}</option>
              <option value="round">
                {cs
                  ? "Eliptický válec · 64 stran"
                  : "Elliptic cylinder · 64 sides"}
              </option>
            </select>
          </label>
          {(["width", "depth", "height"] as const).map((k, i) => (
            <label key={k}>
              {
                (cs
                  ? ["Šířka", "Hloubka", "Výška"]
                  : ["Width", "Depth", "Height"])[i]
              }{" "}
              (mm)
              <input
                type="number"
                min="0.1"
                max="2000"
                step="any"
                className={field}
                value={Number.isFinite(part[k]) ? part[k] : ""}
                onChange={(e) => edit({ ...part, [k]: e.target.valueAsNumber })}
              />
            </label>
          ))}
        </div>
      </div>
      <div className="my-3 flex flex-wrap gap-2">
        <button
          className={button + " text-accent-strong"}
          disabled={!ok}
          onClick={() =>
            download(
              slug + ".stl",
              new Blob([stl(part)], { type: "model/stl" }),
            )
          }
        >
          Export STL
        </button>
        <button
          className={button}
          disabled={!ok}
          onClick={() =>
            download(
              slug + ".json",
              new Blob([JSON.stringify(part)], { type: "application/json" }),
            )
          }
        >
          {cs ? "Uložit JSON" : "Save JSON"}
        </button>
      </div>
      <label>
        {cs ? "Otevřít díl z JSON" : "Open JSON part"}
        <input
          className={field}
          type="file"
          accept=".json"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void open(file);
            e.target.value = "";
          }}
        />
      </label>
      <p role="status">{message}</p>
    </details>
  );
}
