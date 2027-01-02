import { geometry, normal, separated, type Piece, type Point } from "./studio";

// One named mesh per part. Right-handed Z-up mm to glTF Y-up metres.
export function studioGLB(parts: Piece[]) {
  if (!parts.length || parts.length > 8) throw Error("count");
  const groups = parts.map(geometry);
  if (!separated(groups)) throw Error("overlap");
  const data: number[] = [];
  const views: {
    buffer: number;
    byteOffset: number;
    byteLength: number;
    target: number;
  }[] = [];
  const accessors: {
    bufferView: number;
    componentType: number;
    count: number;
    type: string;
    min?: number[];
    max?: number[];
  }[] = [];
  function add(values: Point[], positions: boolean) {
    const bufferView = views.length;
    views.push({
      buffer: 0,
      byteOffset: data.length * 4,
      byteLength: values.length * 12,
      target: 34962,
    });
    const min = [Infinity, Infinity, Infinity],
      max = [-Infinity, -Infinity, -Infinity];
    for (const point of values)
      point.forEach((value, i) => {
        if (!Number.isFinite(value)) throw Error("degenerate");
        data.push(value);
        min[i] = Math.min(value, min[i]);
        max[i] = Math.max(value, max[i]);
      });
    accessors.push({
      bufferView,
      componentType: 5126,
      count: values.length,
      type: "VEC3",
      ...(positions && { min, max }),
    });
    return bufferView;
  }
  const meshes = groups.map(({ faces }) => {
    const vertices: Point[] = [],
      normals: Point[] = [];
    for (const face of faces) {
      const triangle = face.map(([x, y, z]) =>
        [x, z, -y].map((v) => Math.fround(v / 1000)),
      ) as [Point, Point, Point];
      const n = normal(triangle);
      vertices.push(...triangle);
      normals.push(n, n, n);
    }
    return {
      primitives: [
        {
          attributes: {
            POSITION: add(vertices, true),
            NORMAL: add(normals, false),
          },
        },
      ],
    };
  });
  const nodes = meshes.map((_, mesh) => ({ name: "Part " + (mesh + 1), mesh }));
  const json = new TextEncoder().encode(
    JSON.stringify({
      asset: { version: "2.0", generator: "FORMNEXA Studio" },
      scene: 0,
      scenes: [{ nodes: nodes.map((n) => n.mesh) }],
      nodes,
      meshes,
      accessors,
      bufferViews: views,
      buffers: [{ byteLength: data.length * 4 }],
    }),
  );
  const length = Math.ceil(json.length / 4) * 4;
  const file = new ArrayBuffer(28 + length + data.length * 4),
    view = new DataView(file);
  [0x46546c67, 2, file.byteLength, length, 0x4e4f534a].forEach((v, i) =>
    view.setUint32(i * 4, v, true),
  );
  new Uint8Array(file, 20, length).fill(32).set(json);
  view.setUint32(20 + length, data.length * 4, true);
  view.setUint32(24 + length, 0x004e4942, true);
  data.forEach((v, i) => view.setFloat32(28 + length + i * 4, v, true));
  return file;
}
