"use client";
import { ResizePart } from "./resize-part";
import { studioGLB } from "../../lib/studio-glb";
import { ReviewBrief } from "./review-brief";
import { StudioStorage } from "./studio-storage";
import { useState } from "react";
import {
  mesh,
  normal,
  boxOperation,
  rowLayout,
  assemblySTL,
  geometry,
  separated,
  origin,
  validPiece,
  readAssembly,
  type Piece,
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
        (-(x * s + y * c) * 0.5 - (z - part.height / 2) * Math.sqrt(0.75)) *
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
        if (z * 0.5 - (x * s + y * c) * Math.sqrt(0.75) <= 1e-10) return null;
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
export function PartStudio({
  slug,
  locale,
  draft,
  projectId,
}: {
  slug: string;
  locale: string;
  draft: boolean;
  projectId: number;
}) {
  const cs = locale === "cs";
  type State = { parts: Piece[]; index: number };
  const [current, set] = useState<State>({
    parts: [{ ...initial, ...origin }],
    index: 0,
  });
  const [past, back] = useState<State[]>([]),
    [future, forward] = useState<State[]>([]);
  const { parts, index } = current,
    part = parts[index];
  const [angle, rotate] = useState(30),
    [message, notify] = useState("");
  const field =
    "block w-full min-w-0 rounded-md border border-border bg-surface-2 p-2";
  const button =
    "rounded-md border border-border px-3 py-2 motion-safe:transition-colors hover:border-accent disabled:opacity-50";
  const ok = parts.every(validPiece);
  const groups = ok ? parts.map(geometry) : [];
  const proposal = ok && parts.length > 1 ? rowLayout(parts) : null;
  const clear = ok && separated(groups);
  const extent = (k: number) => groups.flatMap((g) => g.bounds[k]);
  const x = extent(0),
    y = extent(1);
  const size = ok
    ? Math.max(
        Math.max(...x) - Math.min(...x),
        Math.max(...y) - Math.min(...y),
      ) * 1.15
    : 1;
  function commit(parts: Piece[], index = current.index) {
    back([...past.slice(-49), current]);
    forward([]);
    set({ parts, index });
    notify("");
  }
  function edit(p: Piece) {
    commit(parts.map((v, i) => (i === index ? p : v)));
  }
  async function open(file: File) {
    try {
      if (file.size > 8192) throw Error();
      commit(readAssembly(await file.text()), 0);
      notify(cs ? "Sestava načtena." : "Assembly loaded.");
    } catch (error) {
      notify(
        error instanceof RangeError
          ? cs
            ? "Nepodporovaná verze sestavy."
            : "Unsupported assembly version."
          : cs
            ? "Neplatný soubor sestavy."
            : "Invalid assembly file.",
      );
    }
  }
  return (
    <details className="my-4 min-w-0 rounded-xl border border-border bg-surface p-4 text-sm">
      <summary className="cursor-pointer font-semibold">
        <Icon name="grid" className="mr-2 inline size-4 text-accent-strong" />
        3D Studio · {cs ? "Sestava" : "Assembly"}
      </summary>
      <p className="my-3 text-muted">
        {cs
          ? "Změny se neukládají automaticky. Uložte soukromou kopii v projektu nebo stáhněte JSON."
          : "Changes are not autosaved. Save a private project copy or download JSON."}
      </p>

      <div className="my-3 flex flex-wrap gap-2">
        <button
          className={button}
          disabled={!past.length}
          onClick={() => {
            forward([current, ...future]);
            set(past[past.length - 1]);
            back(past.slice(0, -1));
            notify("");
          }}
        >
          {cs ? "Zpět" : "Undo"}
        </button>
        <button
          className={button}
          disabled={!future.length}
          onClick={() => {
            back([...past, current]);
            set(future[0]);
            forward(future.slice(1));
            notify("");
          }}
        >
          {cs ? "Znovu" : "Redo"}
        </button>
        <button
          className={button}
          disabled={!ok || parts.length >= 8}
          onClick={() =>
            commit(
              [
                ...parts,
                {
                  ...initial,
                  ...origin,
                  x: Math.min(2000, Math.ceil(Math.max(...x)) + 25),
                },
              ],
              parts.length,
            )
          }
        >
          {cs ? "Přidat díl" : "Add part"}
        </button>
        <button
          className={button}
          disabled={parts.length === 1}
          onClick={() =>
            commit(
              parts.filter((_, i) => i !== index),
              Math.max(0, index - 1),
            )
          }
        >
          {cs ? "Odebrat díl" : "Remove part"}
        </button>
      </div>
      <div className="mb-3 grid min-w-0 grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <p>
            {cs ? "Půdorys sestavy" : "Assembly top view"} · {parts.length}/8
          </p>
          {ok && (
            <svg
              className="mx-auto max-h-48 w-full rounded-lg bg-bg"
              viewBox={[
                (Math.min(...x) + Math.max(...x) - size) / 2,
                (-Math.min(...y) - Math.max(...y) - size) / 2,
                size,
                size,
              ].join(" ")}
              aria-hidden="true"
            >
              {groups.map((g, i) => (
                <polygon
                  key={i}
                  points={g.outline.map(([x, y]) => x + "," + -y).join(" ")}
                  fill={i === index ? "#65A9FF" : "#98A3AF"}
                  fillOpacity={0.65}
                  stroke={i === index ? "#65A9FF" : "#98A3AF"}
                  strokeWidth={size / 200}
                  className="cursor-pointer"
                  onClick={() => set({ parts, index: i })}
                />
              ))}
            </svg>
          )}
        </div>
        <div>
          <label>
            {cs ? "Vybraný díl" : "Selected part"}
            <select
              className={field}
              value={index}
              onChange={(e) => set({ parts, index: +e.target.value })}
            >
              {parts.map((v, i) => (
                <option key={i} value={i}>
                  {i + 1} ·{" "}
                  {v.shape === "block"
                    ? cs
                      ? "Kvádr"
                      : "Block"
                    : cs
                      ? "Válec"
                      : "Cylinder"}
                </option>
              ))}
            </select>
          </label>
          <p className="my-2 text-muted">
            {cs
              ? "Střed základny (mm) a otočení kolem Z (°)"
              : "Base center (mm) and rotation around Z (°)"}
          </p>
          <div className="grid grid-cols-2 gap-2">
            {(["x", "y", "z", "turn"] as const).map((k) => (
              <label key={k}>
                {k === "turn"
                  ? cs
                    ? "Otočení Z"
                    : "Rotation Z"
                  : k.toUpperCase() + " (mm)"}
                <input
                  className={field}
                  type="number"
                  step="any"
                  value={Number.isFinite(part[k]) ? part[k] : ""}
                  onChange={(e) =>
                    edit({ ...part, [k]: e.target.valueAsNumber })
                  }
                />
              </label>
            ))}
          </div>
          {index > 0 && (
            <div className="mt-2 flex flex-wrap gap-2">
              {(["x", "y", "z"] as const).map((k) => (
                <button
                  className={button}
                  key={k}
                  onClick={() => edit({ ...part, [k]: parts[0][k] })}
                >
                  {cs ? "K dílu 1" : "Align to 1"} · {k.toUpperCase()}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
      {!ok && (
        <p role="alert">
          {cs
            ? "Zkontrolujte rozměry, polohu (±2000 mm) a úhel (±360°)."
            : "Check dimensions, position (±2000 mm) and angle (±360°)."}
        </p>
      )}
      {ok && !clear && (
        <p role="alert">
          {cs
            ? "Obálky dílů se dotýkají nebo překrývají. Před exportem je oddělte."
            : "Bounding boxes touch or overlap. Separate them before export."}
        </p>
      )}
      {ok && parts.length === 2 && (
        <details className="my-3 rounded-lg border border-border p-3">
          <summary className="cursor-pointer font-medium">
            {cs ? "Operace s kvádry" : "Block operations"}
          </summary>
          <p className="my-2 text-muted">
            {cs
              ? "Dva překrývající se kvádry bez otočení. Stěny musí ležet na mřížce 0,001 mm. Použít lze jen výsledek ve tvaru jednoho kvádru v mezích editoru. Nahradí oba díly a lze jej vrátit."
              : "Two overlapping blocks with zero rotation and faces on a 0.001 mm grid. Only a single block within editor limits is supported. Applying replaces both parts and can be undone."}
          </p>
          {(["union", "intersection", "subtract"] as const).map((op, i) => {
            const next = boxOperation(parts, op);
            return (
              <div className="flex flex-wrap items-center gap-2 py-1" key={op}>
                <button
                  className={button}
                  disabled={!next}
                  onClick={() => next && commit([next], 0)}
                >
                  {
                    (cs
                      ? ["Sjednotit", "Průnik", "Odečíst 2 od 1"]
                      : ["Union", "Intersection", "Subtract 2 from 1"])[i]
                  }
                </button>
                <span className="text-muted">
                  {next
                    ? [next.width, next.depth, next.height].join(" × ") + " mm"
                    : cs
                      ? "Nelze použít"
                      : "Unavailable"}
                </span>
              </div>
            );
          })}
        </details>
      )}
      {ok && parts.length > 1 && (
        <details
          className="my-3 rounded-lg border border-border bg-bg p-3"
          key={JSON.stringify(parts)}
        >
          <summary className="cursor-pointer text-accent-strong">
            {cs ? "Navrhnout rozestupy" : "Preview spacing"}
          </summary>
          <p className="my-2 text-muted">
            {cs
              ? "Místní výpočet seřadí díly podle čísla podél X s mezerou 5 mm mezi zaokrouhlenými obálkami. Y, Z a otočení zůstanou stejné."
              : "Local calculation places parts in number order along X with 5 mm between rounded bounds. Y, Z and rotation stay unchanged."}
          </p>
          {proposal ? (
            <>
              <ol className="my-3 space-y-1 tabular-nums">
                {proposal.map((p, i) => (
                  <li key={i} className="[overflow-wrap:anywhere]">
                    {cs ? "Díl" : "Part"} {i + 1} · X {parts[i].x} → {p.x} mm
                  </li>
                ))}
              </ol>
              <button
                className={button}
                disabled={proposal.every((p, i) => p.x === parts[i].x)}
                onClick={() => commit(proposal)}
              >
                {cs ? "Použít rozestupy" : "Apply spacing"}
              </button>
            </>
          ) : (
            <p role="status">
              {cs
                ? "Díly se nevejdou do rozsahu souřadnic."
                : "Parts exceed the coordinate range."}
            </p>
          )}
        </details>
      )}
      <p className="my-2 font-medium">
        {cs ? "Detail dílu" : "Part detail"} · {index + 1}
      </p>
      <div className="grid min-w-0 grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          {validPart(part) ? (
            <Preview
              part={part}
              angle={angle + (Number.isFinite(part.turn) ? part.turn : 0)}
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
      {validPiece(part) && (
        <ResizePart
          key={index + JSON.stringify(part)}
          cs={cs}
          piece={part}
          apply={edit}
        />
      )}
      <p className="mt-3 text-muted">
        {cs
          ? "GLB pro náhled používá metry. STL v mm obsahuje samostatná tělesa bez sjednocení. Před tiskem ověřte ve sliceru."
          : "GLB previews use metres. STL in mm contains separate shells without union. Check in a slicer before printing."}
      </p>
      <div className="my-3 flex flex-wrap gap-2">
        <button
          className={button + " text-accent-strong"}
          disabled={!clear}
          onClick={() => {
            try {
              download(
                slug + "-assembly-mm.stl",
                new Blob([assemblySTL(parts)], { type: "model/stl" }),
              );
            } catch {
              notify(
                cs
                  ? "Export selhal. Zvětšete nejmenší rozměry."
                  : "Export failed. Increase the smallest dimensions.",
              );
            }
          }}
        >
          Export STL
        </button>
        <button
          className={button}
          disabled={!clear}
          onClick={() => {
            try {
              download(
                slug + "-assembly.glb",
                new Blob([studioGLB(parts)], { type: "model/gltf-binary" }),
              );
            } catch {
              notify(
                cs
                  ? "GLB nelze vytvořit. Zkontrolujte rozměry a polohu."
                  : "Cannot create GLB. Check dimensions and placement.",
              );
            }
          }}
        >
          Export GLB
        </button>
        <button
          className={button}
          disabled={!ok}
          onClick={() =>
            download(
              slug + ".json",
              new Blob([JSON.stringify({ version: 1, parts })], {
                type: "application/json",
              }),
            )
          }
        >
          {cs ? "Uložit JSON" : "Save JSON"}
        </button>
      </div>
      <label>
        {cs ? "Otevřít sestavu z JSON" : "Open JSON assembly"}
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
      <StudioStorage
        slug={slug}
        projectId={projectId}
        draft={draft}
        cs={cs}
        parts={parts}
        valid={ok}
        clear={clear}
        restore={(p) => commit(p, 0)}
      />
      {ok && <ReviewBrief parts={parts} cs={cs} />}
    </details>
  );
}
