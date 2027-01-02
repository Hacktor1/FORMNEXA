"use client";
import { useState, useRef } from "react";
import { useRouter } from "next/navigation";
import { ApiError } from "../../lib/api";
import {
  clientApiRequest,
  clientUploadProjectAsset,
} from "../../lib/client-api";
import { assemblySTL, readAssembly, type Piece } from "../../lib/studio";

type Copy = { revision: number; project_id: number; assembly: unknown };
type Props = {
  cs: boolean;
  slug: string;
  projectId: number;
  draft: boolean;
  parts: Piece[];
  clear: boolean;
  valid: boolean;
  restore: (parts: Piece[]) => void;
};
const button =
  "rounded-md border border-border px-3 py-2 motion-safe:transition-colors hover:border-accent disabled:opacity-50";
export function StudioStorage({
  cs,
  slug,
  projectId,
  draft,
  parts,
  clear,
  valid,
  restore,
}: Props) {
  const router = useRouter();
  const [revision, setRevision] = useState(0),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState("");
  const path = "/api/projects/me/" + encodeURIComponent(slug) + "/studio";
  const lock = useRef(false);
  async function run(action: "load" | "save" | "remove" | "upload") {
    if (lock.current) return;
    if (
      action === "remove" &&
      !confirm(
        cs
          ? "Odstranit uloženou kopii? Otevřená sestava zůstane."
          : "Delete saved copy? The open assembly will remain.",
      )
    )
      return;
    lock.current = true;
    setBusy(true);
    setMessage("");
    try {
      if (action === "load") {
        const copy = await clientApiRequest<Copy>(path);
        if (copy.project_id !== projectId) throw Error();
        if (copy.assembly) {
          const restored = readAssembly(JSON.stringify(copy.assembly));
          if (
            !confirm(
              cs
                ? "Otevřít uloženou kopii místo místních změn? Lze vrátit krokem Zpět."
                : "Replace local changes with the saved copy? Undo is available.",
            )
          )
            return;
          restore(restored);
        }
        setRevision(copy.revision);
        setMessage(
          copy.assembly
            ? cs
              ? "Kopie načtena."
              : "Copy loaded."
            : cs
              ? "Kopie zatím neexistuje."
              : "No saved copy yet.",
        );
      } else if (action === "upload") {
        const file = new File(
          [assemblySTL(parts)],
          "studio-" + Date.now() + ".stl",
          { type: "model/stl" },
        );
        const asset = await clientUploadProjectAsset(slug, file, {
          studio_project_id: projectId,
        });
        setMessage(
          (cs
            ? "STL přidáno do konceptu. Stav kontroly najdete u souboru "
            : "STL added to draft. Check scan status in files for ") +
            asset.filename,
        );
        router.refresh();
      } else {
        const saved = await clientApiRequest<{ revision: number }>(path, {
          method: "POST",
          body: {
            project_id: projectId,
            revision,
            assembly: action === "remove" ? null : { version: 1, parts },
          },
        });
        setRevision(saved.revision);
        setMessage(
          action === "save"
            ? cs
              ? "Soukromá kopie uložena."
              : "Private copy saved."
            : cs
              ? "Kopie odstraněna."
              : "Copy deleted.",
        );
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 409)
        setMessage(
          action === "upload"
            ? cs
              ? "Projekt už nemusí být koncept. Obnovte stránku."
              : "Project may no longer be a draft. Reload the page."
            : cs
              ? "Na serveru je jiná verze. Stáhněte místní JSON a načtěte kopii."
              : "Server copy differs. Download local JSON and load the saved copy.",
        );
      else if (e instanceof ApiError && e.status === 413)
        setMessage(
          cs
            ? "Zkontrolujte velikost souboru a volnou kvótu."
            : "Check file size and remaining quota.",
        );
      else
        setMessage(
          cs
            ? "Operace se nezdařila. Zkontrolujte přihlášení a soubory projektu."
            : "Operation failed. Check your session and project files.",
        );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return (
    <section className="mt-4 border-t border-border pt-4">
      <h3 className="font-semibold">
        {cs ? "Soukromá kopie v projektu" : "Private project copy"}
      </h3>
      <p className="my-2 text-muted">
        {cs
          ? "Jeden pracovní soubor pouze pro vás. Uložení nevytvoří vydání."
          : "One working copy for you only. Saving does not create a release."}
      </p>
      <fieldset disabled={busy} className="flex min-w-0 flex-wrap gap-2">
        <button
          className={button}
          disabled={!valid}
          onClick={() => run("save")}
        >
          {cs ? "Uložit kopii" : "Save copy"}
        </button>
        <button className={button} onClick={() => run("load")}>
          {cs ? "Načíst kopii" : "Load copy"}
        </button>
        {revision > 0 && (
          <button className={button} onClick={() => run("remove")}>
            {cs ? "Odstranit kopii" : "Delete copy"}
          </button>
        )}
      </fieldset>
      <p className="my-2 text-muted">
        {cs
          ? "STL můžete přidat jen do konceptu. Po kontrole ho lze zveřejnit s projektem."
          : "Add STL only to a draft. After approval it can be published with the project."}
      </p>
      {draft && (
        <button
          className={button + " text-accent-strong"}
          disabled={busy || !clear}
          onClick={() => run("upload")}
        >
          {cs ? "Přidat STL do konceptu" : "Add STL to draft"}
        </button>
      )}
      <p role="status" className="mt-2 break-words">
        {busy ? (cs ? "Pracuji…" : "Working…") : message}
      </p>
    </section>
  );
}
