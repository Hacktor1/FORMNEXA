export type Part = {
  shape: "block" | "round";
  width: number;
  depth: number;
  height: number;
};
export type Point = [number, number, number];
type Face = [Point, Point, Point];
export function validPart(p: Part) {
  return (
    !!p &&
    (p.shape === "block" || p.shape === "round") &&
    [p.width, p.depth, p.height].every(
      (x) => Number.isFinite(x) && x >= 0.1 && x <= 2000,
    )
  );
}
// Counterclockwise cross-section extruded from the XY workplane, millimetres.
export function mesh(p: Part): Face[] {
  if (!validPart(p)) throw Error("dimensions");
  const w = p.width / 2,
    d = p.depth / 2,
    h = p.height;
  const ring: Point[] =
    p.shape === "block"
      ? [
          [-w, -d, 0],
          [w, -d, 0],
          [w, d, 0],
          [-w, d, 0],
        ]
      : Array.from({ length: 64 }, (_, i) => [
          w * Math.cos((i * Math.PI) / 32),
          d * Math.sin((i * Math.PI) / 32),
          0,
        ]);
  const top = ([x, y]: Point): Point => [x, y, h];
  const faces: Face[] = [];
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % ring.length];
    faces.push([a, b, top(b)], [a, top(b), top(a)]);
    if (i > 0 && i < ring.length - 1)
      faces.push([ring[0], b, a], [top(ring[0]), top(a), top(b)]);
  });
  return faces;
}
export function normal([a, b, c]: Face): Point {
  const [x, y, z] = b.map((v, i) => v - a[i]),
    [u, v, w] = c.map((v, i) => v - a[i]);
  const n = [y * w - z * v, z * u - x * w, x * v - y * u];
  return n.map((t) => t / Math.hypot(...n)) as Point;
}
export function stl(p: Part) {
  const faces = mesh(p),
    data = new ArrayBuffer(84 + 50 * faces.length),
    view = new DataView(data);
  view.setUint32(80, faces.length, true);
  faces.forEach((face, i) =>
    [...normal(face), ...face.flat()].forEach((x, j) =>
      view.setFloat32(84 + 50 * i + 4 * j, x, true),
    ),
  );
  return data;
}
