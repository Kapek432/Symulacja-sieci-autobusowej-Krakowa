export type Stop = [name: string, x: number, y: number];
export type RoutePattern = { direction: string; line: number[]; stops: Stop[] };
export type RouteData = {
  schema_version: 1;
  test_summary_sha256: string;
  days: Record<string, Record<string, number[]>>;
  patterns: RoutePattern[];
};
export type Basemap = {
  schema_version: 1;
  attribution: string;
  license: string;
  bounds: [number, number, number, number];
  lines: ["road" | "water" | "water-area" | "boundary", number[]][];
};

export function mapSelection(data: RouteData, route: string, days: string[], date: string) {
  if (date) {
    const ids = data.days[date]?.[route];
    return ids ? { day: date, patterns: ids.map((id) => data.patterns[id]) } : null;
  }

  const variants = new Map<string, { day: string; ids: number[]; count: number }>();
  for (const day of days) {
    const ids = data.days[day]?.[route];
    if (!ids) continue;
    const key = ids.join(",");
    const existing = variants.get(key);
    if (existing) existing.count++;
    else variants.set(key, { day, ids, count: 1 });
  }
  // Przy remisie zachowujemy pierwszą dobę w kolejności chronologicznej.
  const typical = Array.from(variants.values()).sort((a, b) => b.count - a.count)[0];
  return typical ? { day: typical.day, patterns: typical.ids.map((id) => data.patterns[id]) } : null;
}

export function mapBounds(patterns: RoutePattern[], width: number, height: number) {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  function visit(x: number, y: number) {
    minX = Math.min(minX, x);
    minY = Math.min(minY, y);
    maxX = Math.max(maxX, x);
    maxY = Math.max(maxY, y);
  }
  for (const { line, stops } of patterns) {
    for (let index = 0; index < line.length; index += 2) visit(line[index], line[index + 1]);
    for (const [, x, y] of stops) visit(x, y);
  }
  const inset = Math.min(30, width / 8, height / 8);
  const scale = Math.max((maxX - minX) / (width - 2 * inset), (maxY - minY) / (height - 2 * inset), 0.5);
  return {
    x: (minX + maxX - width * scale) / 2,
    y: (minY + maxY - height * scale) / 2,
    width: width * scale,
    height: height * scale,
    scale,
  };
}

export function endpointLabels(patterns: RoutePattern[], box: ReturnType<typeof mapBounds>) {
  const endpoints = new Map<string, Stop>();
  for (const { stops } of patterns) {
    for (const stop of [stops[0], stops[stops.length - 1]]) {
      if (!endpoints.has(stop[0])) endpoints.set(stop[0], stop);
    }
  }

  const width = box.width / box.scale;
  const height = box.height / box.scale;
  const labelWidth = Math.min(180, width - 16);
  const labelHeight = 38;
  const placed: { name: string; x: number; y: number; left: number; top: number }[] = [];
  for (const [name, worldX, worldY] of endpoints.values()) {
    const x = (worldX - box.x) / box.scale;
    const y = (worldY - box.y) / box.scale;
    const left = Math.max(8, Math.min(x - labelWidth / 2, width - labelWidth - 8));
    const above = Math.max(4, y - labelHeight - 8);
    const below = Math.min(height - labelHeight - 4, y + 8);
    // Przy gęsto położonych końcach szukamy miejsca w sąsiednim wierszu etykiet.
    const candidates = y < labelHeight + 12 ? [below, above] : [above, below];
    const top = [0, -1, 1, -2, 2, -3, 3].flatMap((offset) =>
      candidates.map((candidate) => candidate + offset * labelHeight))
      .find((candidate) => candidate >= 4 && candidate + labelHeight <= height - 4 &&
        placed.every((other) => Math.abs(other.left - left) >= labelWidth ||
          Math.abs(other.top - candidate) >= labelHeight)) ?? candidates[0];
    placed.push({ name, x, y, left, top });
  }
  return { width: labelWidth, height: labelHeight, labels: placed };
}
