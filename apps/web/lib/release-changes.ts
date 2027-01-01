import type { ProjectRelease } from "./api";

type File = ProjectRelease["files"][number];
export type Change = { kind: "added" | "removed" | "changed"; before?: File; after?: File };

// Match exact copies first, including repeated names and repeated bytes.
export function releaseChanges(before: File[], after: File[]): Change[] {
  const result: Change[] = [];
  const names = new Set([...before, ...after].map((file) => file.filename));
  for (const name of names) {
    const remaining = after.filter((file) => file.filename === name);
    const old = before.filter((file) => {
      if (file.filename !== name) return false;
      const index = remaining.findIndex((next) => next.sha256 === file.sha256);
      if (index === -1) return true;
      remaining.splice(index, 1);
      return false;
    });
    for (let i = 0; i < Math.max(old.length, remaining.length); i++) {
      result.push({
        kind: !old[i] ? "added" : !remaining[i] ? "removed" : "changed",
        before: old[i], after: remaining[i],
      });
    }
  }
  return result;
}
