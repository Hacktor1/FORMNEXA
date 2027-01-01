import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { csv, mapParts, unmapped } from "./bom-csv";
const map = { references: 0, part: 1, quantity: 2, dnp: 3, manufacturer: 4 };
test("KiCad and Fusion samples use different explicit mappings", () => {
  const rows = (file: string) =>
    csv(readFileSync("e2e/fixtures/" + file + ".csv", "utf8")).rows;
  expect(mapParts(rows("kicad"), map)[0]).toEqual({
    references: "r1, R2",
    part: "LED-xY",
    manufacturer: "Demo, Lab",
    quantity: 2,
    dnp: true,
  });
  expect(
    mapParts(rows("fusion"), {
      ...unmapped,
      part: 0,
      quantity: 1,
      references: 2,
      dnp: 3,
    })[0].dnp,
  ).toBe(false);
});
test("invalid CSV and ambiguous BOM data fail closed", () => {
  for (const value of [
    'a,b,c\n"x,y,z',
    "a,a,c\nx,y,z",
    "a,b,c\nx,y",
    "a,b,c\n" + "x,y,z\n".repeat(101),
  ])
    expect(() => csv(value)).toThrow();
  for (const row of [
    ["R1, r1", "part", "2", ""],
    ["R1", "part", "2", ""],
    ["R1", "part", "1", "maybe"],
    ["../", "part", "1", ""],
    ["R1", "=1", "1", "No"],
  ])
    expect(() => mapParts([row], map)).toThrow();
  const good = ["R1", "part", "1", "yes"];
  expect(() => mapParts([good, good], map)).toThrow();
  expect(() => mapParts([good], { ...map, part: 0 })).toThrow();
});
