import { it, expect } from "vitest";
import { studioGLB } from "./studio-glb";
import { origin, type Piece } from "./studio";
const block: Piece = {
  ...origin,
  shape: "block",
  width: 62,
  depth: 25,
  height: 10,
};
it("decodes each GLB mesh back to the expected mm coordinates and face normals", () => {
  const file = studioGLB([
    block,
    { ...block, width: 40, x: 75, y: 4, z: 3, turn: 90 },
  ]);
  const bin = new DataView(file),
    size = bin.getUint32(12, true);
  expect(bin.getUint32(8, true)).toBe(file.byteLength);
  expect(bin.getUint32(0, true)).toBe(0x46546c67);
  const doc = JSON.parse(
    new TextDecoder().decode(new Uint8Array(file, 20, size)),
  );
  expect(doc.nodes).toHaveLength(2);
  expect(doc.buffers[0].byteLength).toBe(file.byteLength - size - 28);
  for (const [j, center] of [
    [0, 0, 5],
    [75, 4, 8],
  ].entries()) {
    const attr = doc.meshes[j].primitives[0].attributes;
    function read(id: number, i: number) {
      const accessor = doc.accessors[id];
      expect(accessor.count).toBe(36);
      const offset =
        28 + size + doc.bufferViews[accessor.bufferView].byteOffset + i * 12;
      const [x, y, z] = [0, 4, 8].map((k) => bin.getFloat32(offset + k, true));
      return [x, -z, y];
    }
    const points = Array.from({ length: 36 }, (_, i) => {
      const point = read(attr.POSITION, i).map((v) => v * 1000),
        n = read(attr.NORMAL, i);
      expect(Math.hypot(...n)).toBeCloseTo(1);
      expect(
        n.reduce((s, x, k) => s + x * (point[k] - center[k]), 0),
      ).toBeGreaterThan(0);
      return point;
    });
    const bounds = [0, 1, 2].map((k) =>
      [
        Math.min(...points.map((p) => p[k])),
        Math.max(...points.map((p) => p[k])),
      ].map((v) => +v.toFixed(3)),
    );
    expect(bounds).toEqual(
      j
        ? [
            [62.5, 87.5],
            [-16, 24],
            [3, 13],
          ]
        : [
            [-31, 31],
            [-12.5, 12.5],
            [0, 10],
          ],
    );
  }
  expect(() => studioGLB([block, block])).toThrow("overlap");
});
