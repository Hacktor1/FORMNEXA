import { it, expect } from "vitest";
import { releaseChanges } from "./release-changes";
const file = (filename: string, sha256: string) => ({ filename, sha256, size: 3 });

it("pairs identical duplicates before changed files and never mutates history", () => {
  const a = file("a", "1"), b = file("a", "2"), c = file("a", "3");
  const before = [a, a, b], after = [b, c, a];
  expect(releaseChanges(before, after)).toEqual([{ kind: "changed", before: a, after: c }]);
  expect(before).toEqual([a, a, b]);
  expect(after).toEqual([b, c, a]);
  expect(releaseChanges(before, [b, a, a])).toEqual([]);
});

it("tracks additions, removals and renames", () => {
  expect(releaseChanges([file("a", "1")], [file("b", "1")]).map((x) => x.kind))
    .toEqual(["removed", "added"]);
});
