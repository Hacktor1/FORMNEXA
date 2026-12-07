export function modelCountLabel(count: number, total?: number): string {
  if (count === 1) {
    return `1 model${total !== undefined && total > 1 ? ` z ${total}` : ""}`;
  }
  if (count >= 2 && count <= 4) {
    return `${count} modely${total !== undefined && total > count ? ` z ${total}` : ""}`;
  }
  return `${count} modelů${total !== undefined && total > count ? ` z ${total}` : ""}`;
}

export function modelRangeLabel(
  offset: number,
  limit: number,
  total: number,
): string {
  if (total <= 0) {
    return "0 modelů";
  }
  const start = Math.min(offset + 1, total);
  const end = Math.max(start, Math.min(offset + limit, total));
  return `${start}–${end} z ${total}`;
}