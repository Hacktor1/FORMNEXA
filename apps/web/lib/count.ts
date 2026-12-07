export function modelCountLabel(count: number): string {
  if (count === 1) {
    return "1 model";
  }
  if (count >= 2 && count <= 4) {
    return `${count} modely`;
  }
  return `${count} modelů`;
}