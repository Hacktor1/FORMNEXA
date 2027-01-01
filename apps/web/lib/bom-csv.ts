import type { Placement } from "./api";

export const columns = [
  "references",
  "part",
  "quantity",
  "dnp",
  "manufacturer",
] as const;
export type Mapping = Record<(typeof columns)[number], number>;
export const unmapped: Mapping = {
  references: -1,
  part: -1,
  quantity: -1,
  dnp: -1,
  manufacturer: -1,
};

function split(line: string, delimiter: string) {
  const values: string[] = [];
  let field = "",
    quoted = false,
    closed = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (quoted) {
      if (c !== '"') field += c;
      else if (line[i + 1] === '"') {
        field += '"';
        i++;
      } else {
        quoted = false;
        closed = true;
      }
    } else if (c === delimiter) {
      if (values.length >= 39) throw Error();
      values.push(field.trim());
      field = "";
      closed = false;
    } else if (closed) throw Error();
    else if (c === '"') {
      if (field) throw Error();
      quoted = true;
    } else field += c;
  }
  if (quoted) throw Error();
  return [...values, field.trim()];
}

export function csv(text: string) {
  if (text.length > 262144 || /[\p{Cc}]/u.test(text.replace(/[\r\n]/g, "")))
    throw Error();
  const lines = text
    .replace(/^\uFEFF/, "")
    .trimEnd()
    .split(/\r\n?|\n/);
  if (lines.length < 2 || lines.length > 101) throw Error();
  const delimiter = lines[0].includes(";") ? ";" : ",";
  const [headers, ...rows] = lines.map((line) => split(line, delimiter));
  if (
    headers.length < 3 ||
    new Set(headers.map((v) => v.toLowerCase())).size !== headers.length ||
    headers.some((h) => !h || h.length > 100) ||
    rows.some((r) => r.length !== headers.length)
  )
    throw Error();
  return { headers, rows };
}

export function mapParts(rows: string[][], m: Mapping): Placement[] {
  const indexes = columns.map((k) => m[k]).filter((n) => n >= 0);
  if (
    new Set(indexes).size !== indexes.length ||
    m.references < 0 ||
    m.part < 0 ||
    m.quantity < 0 ||
    m.dnp === -1
  )
    throw Error("mapping");
  const seen = new Set<string>();
  return rows.map((row, i) => {
    const fail = () => {
      throw Error(String(i + 2));
    };
    const refs = row[m.references].split(",").map((s) => s.trim());
    const references = refs.join(", ");
    for (const ref of refs) {
      if (!/^[A-Za-z][A-Za-z0-9_-]*$/.test(ref) || seen.has(ref.toUpperCase()))
        fail();
      seen.add(ref.toUpperCase());
    }
    const part = row[m.part],
      manufacturer = row[m.manufacturer] ?? "",
      qty = row[m.quantity];
    const flag = m.dnp === -2 ? "no" : row[m.dnp].toLowerCase();
    if (
      !part ||
      part.length > 100 ||
      manufacturer.length > 100 ||
      references.length > 240 ||
      [part, manufacturer].some((v) => /^[=+@-]/.test(v)) ||
      !/^\d+$/.test(qty) ||
      Number(qty) !== refs.length ||
      ![
        "",
        "0",
        "no",
        "false",
        "ne",
        "1",
        "yes",
        "true",
        "ano",
        "dnp",
      ].includes(flag)
    )
      fail();
    return {
      references,
      part,
      manufacturer,
      quantity: Number(qty),
      dnp: ["1", "yes", "true", "ano", "dnp"].includes(flag),
    };
  });
}
