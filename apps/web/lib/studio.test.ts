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
