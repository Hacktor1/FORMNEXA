import { expect, it } from "vitest";
import { mesh, stl, validPart, type Part } from "./studio";
const p: Part = { shape: "block", width: 40, depth: 20, height: 8 };
for (const shape of ["block", "round"] as const)
  it("exports a closed outward " + shape, () => {
    const part = { ...p, shape },
      faces = mesh(part),
      data = new DataView(stl(part));
    expect(data.byteLength).toBe(84 + faces.length * 50);
    expect(data.getUint32(80, true)).toBe(faces.length);
    const edges = new Set<string>();
    faces.forEach((face, i) => {
      face.forEach((a, j) => {
        const b = face[(j + 1) % 3];
        if (!edges.delete(b + "→" + a)) edges.add(a + "→" + b);
      });
      const n = [0, 1, 2].map((j) =>
        data.getFloat32(84 + 50 * i + 4 * j, true),
      );
      expect(Math.hypot(...n)).toBeCloseTo(1);
      expect(
        n.reduce((s, x, k) => s + x * (face[0][k] - (k === 2 ? 4 : 0)), 0),
      ).toBeGreaterThan(0);
    });
    expect(edges.size).toBe(0);
  });
it("rejects invalid dimensions", () => {
  for (const height of [0, -1, Infinity, NaN, 2001])
    expect(validPart({ ...p, height })).toBe(false);
});
import { assemblySTL, geometry, readAssembly, origin } from "./studio";
const block = { ...p, ...origin };
it("rotates about the base center then translates and exports separate shells", () => {
  const next = { ...block, turn: 90, x: 60, y: -2, z: 3 };
  expect(geometry(next).bounds).toEqual([
    [50, 70],
    [-22, 18],
    [3, 11],
  ]);
  expect(geometry(next).outline.length).toBe(4);
  const view = new DataView(assemblySTL([block, next]));
  expect(view.getUint32(80, true)).toBe(24);
  expect(view.getFloat32(696, true)).toBe(70);
  for (const x of [0, 40])
    expect(() => assemblySTL([block, { ...block, x }])).toThrow();
  expect(() => assemblySTL([block, { ...block, z: 9 }])).not.toThrow();
});
it("loads legacy parts and checks assembly limits", () => {
  expect(readAssembly(JSON.stringify(p))).toEqual([block]);
  for (const parts of [
    [],
    Array(9).fill(block),
    [{ ...block, x: 2001 }],
    [p],
    [{ ...block, turn: "0" }],
  ])
    expect(() => readAssembly(JSON.stringify({ version: 1, parts }))).toThrow();
});

it("reads legacy dimensions unchanged and independently decodes both exported solids", () => {
  const legacy = { shape: "block", width: 62, depth: 25, height: 10 };
  const first = readAssembly(JSON.stringify(legacy))[0];
  expect(first).toEqual({ ...legacy, ...origin });
  const parts = [first, { ...block, x: 75, y: 4, z: 3, turn: 90 }];
  expect(readAssembly(JSON.stringify({ version: 1, parts }))).toEqual(parts);
  expect(() => readAssembly(JSON.stringify({ version: 2, parts }))).toThrow(
    "version",
  );
  const data = new DataView(assemblySTL(parts));
  expect(data.byteLength).toBe(84 + 24 * 50);
  const all: number[][] = [];
  const bounds = (points: number[][]) =>
    [0, 1, 2].map((i) => [
      Math.min(...points.map((p) => p[i])),
      Math.max(...points.map((p) => p[i])),
    ]);
  for (const [j, center] of [
    [0, 0, 5],
    [75, 4, 7],
  ].entries()) {
    const points: number[][] = [];
    for (let i = 0; i < 12; i++) {
      const base = 84 + (12 * j + i) * 50;
      const vector = (k: number) =>
        [0, 1, 2].map((axis) =>
          data.getFloat32(base + k * 12 + axis * 4, true),
        );
      const [n, a, b, c] = [0, 1, 2, 3].map(vector);
      points.push(a, b, c);
      const u = b.map((v, k) => v - a[k]),
        v = c.map((t, k) => t - a[k]);
      const cross = [0, 1, 2].map(
        (k) =>
          u[(k + 1) % 3] * v[(k + 2) % 3] - u[(k + 2) % 3] * v[(k + 1) % 3],
      );
      n.forEach((x, k) =>
        expect(x).toBeCloseTo(cross[k] / Math.hypot(...cross)),
      );
      expect(
        n.reduce((sum, x, k) => sum + x * (a[k] - center[k]), 0),
      ).toBeGreaterThan(0);
    }
    expect(bounds(points)).toEqual(
      j
        ? [
            [65, 85],
            [-16, 24],
            [3, 11],
          ]
        : [
            [-31, 31],
            [-12.5, 12.5],
            [0, 10],
          ],
    );
    all.push(...points);
  }
  expect(bounds(all)).toEqual([
    [-31, 85],
    [-16, 24],
    [0, 11],
  ]);
});

import { rowLayout } from "./studio";
it("previews spacing without changing transforms or exceeding position limits", () => {
  const parts = [block, { ...block, turn: 90, y: 3, z: 4 }];
  const next = rowLayout(parts)!;
  expect(next.map((p) => p.x)).toEqual([-12.5, 22.5]);
  expect(next[1]).toEqual({ ...parts[1], x: 22.5 });
  expect(parts[0].x).toBe(0);
  expect(rowLayout(Array(4).fill({ ...block, width: 2000 }))).toBeNull();
  expect(rowLayout(next)).toEqual(next);
});

import { boxOperation } from "./studio";
it("keeps only exact single-block Boolean results with closed outward STL", () => {
  const pair = [block, { ...block, x: 25 }];
  for (const [op, left, right] of [
    ["intersection", 5, 20],
    ["union", -20, 45],
    ["subtract", -20, 5],
  ] as const) {
    const result = boxOperation(pair, op)!;
    expect(geometry(result).bounds).toEqual([
      [left, right],
      [-10, 10],
      [0, 8],
    ]);
    const reopened = readAssembly(
      JSON.stringify({ version: 1, parts: [result] }),
    );
    expect(reopened).toEqual([result]);
    const view = new DataView(assemblySTL(reopened));
    const edges = new Map<string, number>();
    let volume = 0;
    for (let i = 0; i < 12; i++) {
      const vec = (k: number) =>
        [0, 1, 2].map((j) =>
          view.getFloat32(84 + 50 * i + 12 * k + 4 * j, true),
        );
      const [n, a, b, c] = [0, 1, 2, 3].map(vec);
      expect(
        n.reduce((s, v, k) => s + v * (a[k] - [result.x, 0, 4][k]), 0),
      ).toBeGreaterThan(0);
      volume +=
        a.reduce(
          (s, x, k) =>
            s +
            x *
              (b[(k + 1) % 3] * c[(k + 2) % 3] -
                b[(k + 2) % 3] * c[(k + 1) % 3]),
          0,
        ) / 6;
      for (const [u, v] of [
        [a, b],
        [b, c],
        [c, a],
      ]) {
        const key = u + ":" + v;
        edges.set(key, (edges.get(key) ?? 0) + 1);
      }
    }
    expect(volume).toBeCloseTo((right - left) * 20 * 8);
    expect(edges.size).toBe(36);
    for (const key of edges.keys())
      expect(edges.get(key.split(":").reverse().join(":"))).toBe(1);
  }
  for (const other of [
    { ...block, x: 40 },
    { ...block, x: 40.0001 },
    { ...block, turn: 1 },
    { ...block, shape: "round" as const },
  ]) {
    expect(boxOperation([block, other], "intersection")).toBeNull();
  }
  expect(boxOperation([block, { ...block, x: 5, y: 4 }], "union")).toBeNull();
  expect(boxOperation([block, { ...block, width: 10 }], "subtract")).toBeNull();
  expect(boxOperation([block, block], "subtract")).toBeNull();
});

import { resizePiece } from "./studio";
it("scales around a fixed base and sizes circular footprints without moving other axes", () => {
  const placed = { ...block, x: 15, y: 7, z: 4, turn: 90 };
  const resized = resizePiece(placed, "depth", 30)!;
  expect(resized).toEqual({ ...placed, width: 60, depth: 30, height: 12 });
  expect(geometry(resized).bounds).toEqual([
    [0, 30],
    [-23, 37],
    [4, 16],
  ]);
  expect(resizePiece(placed, "diameter", 16)).toBeNull();
  expect(resizePiece(placed, "depth", 2000)).toBeNull();
  expect(resizePiece(placed, "height", NaN)).toBeNull();
  const cylinder = resizePiece({ ...placed, shape: "round" }, "diameter", 16)!;
  expect(geometry(cylinder).bounds).toEqual([
    [7, 23],
    [-1, 15],
    [4, 12],
  ]);
  expect(
    readAssembly(JSON.stringify({ version: 1, parts: [cylinder] })),
  ).toEqual([cylinder]);
});
