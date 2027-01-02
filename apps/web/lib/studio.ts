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
  return binary(mesh(p));
}
function binary(faces: Face[]) {
  const data = new ArrayBuffer(84 + 50 * faces.length),
    view = new DataView(data);
  view.setUint32(80, faces.length, true);
  faces.forEach((face, i) =>
    [...normal(face), ...face.flat()].forEach((x, j) =>
      view.setFloat32(84 + 50 * i + 4 * j, x, true),
    ),
  );
  return data;
}
export type Piece = Part & { x: number; y: number; z: number; turn: number };
export const origin = { x: 0, y: 0, z: 0, turn: 0 };
export function validPiece(p: Piece) {
  return (
    validPart(p) &&
    [p.x, p.y, p.z, p.turn].every(Number.isFinite) &&
    Math.max(Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)) <= 2000 &&
    Math.abs(p.turn) <= 360
  );
}
export function readAssembly(text: string): Piece[] {
  const value = JSON.parse(text);
  if (
    value &&
    typeof value === "object" &&
    "version" in value &&
    value.version !== 1
  )
    throw new RangeError("version");
  const rows =
    value.version === 1
      ? value.parts
      : !("version" in value) && !("parts" in value)
        ? [{ ...value, ...origin }]
        : null;
  if (
    !Array.isArray(rows) ||
    !rows.length ||
    rows.length > 8 ||
    !rows.every(validPiece)
  )
    throw Error("assembly");
  return rows.map(({ shape, width, depth, height, x, y, z, turn }) => ({
    shape,
    width,
    depth,
    height,
    x,
    y,
    z,
    turn,
  }));
}
export function geometry(p: Piece) {
  if (!validPiece(p)) throw Error("piece");
  const a = (p.turn * Math.PI) / 180,
    c = p.turn % 90 === 0 ? Math.round(Math.cos(a)) || 0 : Math.cos(a),
    s = p.turn % 90 === 0 ? Math.round(Math.sin(a)) || 0 : Math.sin(a);
  function place([x, y, z]: Point): Point {
    return [p.x + x * c - y * s, p.y + x * s + y * c, p.z + z].map(
      Math.fround,
    ) as Point;
  }
  const faces = mesh(p).map((face) => face.map(place) as Face);
  const vertices = faces.flat();
  const bounds = [0, 1, 2].map((i) => {
    const v = vertices.map((point) => point[i]);
    return [Math.min(...v), Math.max(...v)];
  });
  const outline = faces
    .filter(([a, b, c]) => a[2] === b[2] && a[2] !== c[2])
    .map(([a]) => a);
  return { faces, bounds, outline };
}
export function separated(groups: ReturnType<typeof geometry>[]) {
  return groups.every(({ bounds: a }, i) =>
    groups
      .slice(i + 1)
      .every(({ bounds: b }) =>
        a.some(([min, max], k) => max < b[k][0] || min > b[k][1]),
      ),
  );
}
export function assemblySTL(parts: Piece[]) {
  if (!parts.length || parts.length > 8) throw Error("count");
  const groups = parts.map(geometry);
  if (!separated(groups)) throw Error("overlap");
  const faces = groups.flatMap((g) => g.faces);
  if (faces.some((f) => !normal(f).every(Number.isFinite)))
    throw Error("degenerate");
  const data = binary(faces);
  new Uint8Array(data).set(
    new TextEncoder().encode("FORMNEXA mm - separate shells, no union"),
  );
  return data;
}

// Conservative X intervals, independent of Y/Z. Round outwards to keep at least 5 mm.
export function rowLayout(parts: Piece[]): Piece[] | null {
  if (parts.length < 2 || parts.length > 8 || !parts.every(validPiece))
    return null;
  const half = parts.map(
    (p) =>
      Math.ceil(
        Math.max(...geometry({ ...p, x: 0 }).bounds[0].map(Math.abs)) * 100,
      ) / 100,
  );
  const span = half.reduce((n, h) => n + 2 * h, 0) + 5 * (parts.length - 1);
  let cursor = -span / 2;
  const result = parts.map((p, i) => {
    const x = Number((cursor + half[i]).toFixed(3));
    cursor += 2 * half[i] + 5;
    return { ...p, x };
  });
  if (!result.every(validPiece) || !separated(result.map(geometry)))
    return null;
  return result;
}

// Integer micrometres avoid treating a small gap as a coincident plane.
// Only return solids representable by the existing single-block schema.
export function boxOperation(
  parts: Piece[],
  op: "intersection" | "union" | "subtract",
): Piece | null {
  if (
    parts.length !== 2 ||
    parts.some((p) => !validPiece(p) || p.shape !== "block" || p.turn !== 0)
  )
    return null;
  const boxes = parts.map((p) =>
    [
      [p.x - p.width / 2, p.x + p.width / 2],
      [p.y - p.depth / 2, p.y + p.depth / 2],
      [p.z, p.z + p.height],
    ].map((pair) => pair.map((n) => n * 1000)),
  );
  if (boxes.flat(2).some((v) => Math.abs(Math.round(v) - v) > 1e-8))
    return null;
  const [a, b] = boxes.map((box) => box.map((pair) => pair.map(Math.round)));
  const overlap = a.map(([lo, hi], i) => [
    Math.max(lo, b[i][0]),
    Math.min(hi, b[i][1]),
  ]);
  if (overlap.some(([lo, hi]) => hi <= lo)) return null;
  let result = overlap;
  if (op === "union") {
    const span = a.map(([lo, hi], i) => [
      Math.min(lo, b[i][0]),
      Math.max(hi, b[i][1]),
    ]);
    const volume = (box: number[][]) =>
      box.reduce((v, [lo, hi]) => v * BigInt(hi - lo), BigInt(1));
    if (volume(span) !== volume(a) + volume(b) - volume(overlap)) return null;
    result = span;
  }
  if (op === "subtract") {
    const cuts = overlap.map(([lo, hi], i) => [lo - a[i][0], a[i][1] - hi]);
    if (cuts.flat().filter((v) => v > 0).length !== 1) return null;
    result = a.map(([lo, hi], i) =>
      cuts[i][0]
        ? [lo, overlap[i][0]]
        : cuts[i][1]
          ? [overlap[i][1], hi]
          : [lo, hi],
    );
  }
  const [[l, r], [f, t], [z, h]] = result;
  const p: Piece = {
    shape: "block",
    x: (l + r) / 2000,
    y: (f + t) / 2000,
    z: z / 1000,
    turn: 0,
    width: (r - l) / 1000,
    depth: (t - f) / 1000,
    height: (h - z) / 1000,
  };
  return validPiece(p) ? p : null;
}

export type FitAxis = "width" | "depth" | "height" | "diameter";
export function resizePiece(
  piece: Piece,
  axis: FitAxis,
  value: number,
): Piece | null {
  if (
    !validPiece(piece) ||
    !Number.isFinite(value) ||
    value < 0.1 ||
    value > 2000
  )
    return null;
  if (axis === "diameter")
    return piece.shape === "round"
      ? { ...piece, width: value, depth: value }
      : null;
  const factor = value / piece[axis];
  const next = {
    ...piece,
    width: piece.width * factor,
    depth: piece.depth * factor,
    height: piece.height * factor,
    [axis]: value,
  };
  return validPiece(next) ? next : null;
}
