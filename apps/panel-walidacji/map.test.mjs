import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import test from "node:test";
import { endpointLabels, mapBounds, mapSelection } from "./src/mapData.ts";

function artifact(name) {
  return JSON.parse(readFileSync(new URL(`../../docs/benchmarks/final-v1/${name}.json`, import.meta.url), "utf8"));
}

const routes = artifact("test-route-map");
const results = artifact("test-panel");
const manifest = artifact("reproduction-manifest");

test("geometria obejmuje wszystkie ocenione pary i pochodzi z zamrożonego rozkładu", () => {
  assert.equal(routes.test_summary_sha256, results.test_summary_sha256);
  assert.deepEqual(Object.keys(routes.days), Object.keys(results.days));
  const frozen = Object.entries(manifest.extended_data_files)
    .filter(([name]) => name.startsWith("raw-inputs/static/GTFS_KRK_A_") && name.endsWith(".zip"));
  assert.equal(Object.keys(routes.gtfs_sha256).length, frozen.length);
  for (const [name, hash] of frozen) {
    assert.equal(routes.gtfs_sha256[name.split("GTFS_KRK_A_")[1].slice(0, -4)], hash);
  }
  for (const variants of Object.values(routes.days).flatMap(Object.values)) {
    assert.ok(variants.length > 0);
    for (const id of variants) {
      const { line, stops } = routes.patterns[id];
      assert.ok(line.length >= 4 && line.length % 2 === 0 && line.every(Number.isFinite));
      assert.ok(stops.length >= 2 && stops.every(([name, x, y]) => name && Number.isFinite(x) && Number.isFinite(y)));
    }
  }
  for (const { service_date, route_id } of results.rows) {
    assert.ok(routes.days[service_date][route_id]?.length);
  }
});

test("dokładna doba ma pierwszeństwo, a grupa pokazuje najczęstszy wariant", () => {
  const patterns = [{ direction: "0" }, { direction: "1" }, { direction: "0a" }];
  const dates = ["2026-11-07", "2026-11-08", "2026-11-09", "2026-11-10"];
  const data = { days: {
    [dates[0]]: { 179: [0, 1] },
    [dates[1]]: { 179: [1, 2] },
    [dates[2]]: { 179: [1, 2] },
    [dates[3]]: {},
  }, patterns };
  assert.equal(mapSelection(data, "179", dates, "").day, dates[1]);
  assert.deepEqual(mapSelection(data, "179", dates, dates[0]).patterns, patterns.slice(0, 2));
  assert.equal(mapSelection(data, "179", dates.slice(0, 2), "").day, dates[0]);
  assert.equal(mapSelection(data, "179", dates, dates[3]), null);
});

test("kadrowanie obejmuje oba kierunki 179 i wszystkie przystanki", () => {
  const { patterns } = mapSelection(routes, "179", [], "2026-11-09");
  assert.equal(patterns.length, 2);
  for (const [width, height] of [[1400, 560], [320, 360]]) {
    const box = mapBounds(patterns, width, height);
    assert.ok(Math.abs(box.width / box.height - width / height) < 1e-8);
    for (const { line, stops } of patterns) {
      const points = stops.map(([, x, y]) => [x, y]);
      for (let index = 0; index < line.length; index += 2) points.push([line[index], line[index + 1]]);
      for (const [x, y] of points) {
        assert.ok(x > box.x && x < box.x + box.width && y > box.y && y < box.y + box.height);
      }
    }
  }
});

test("podkład zawiera drogi, obrysy rzek i granicę miasta", () => {
  const kinds = new Set(artifact("panel-basemap").lines.map(([kind]) => kind));
  for (const kind of ["road", "water-area", "boundary"]) assert.ok(kinds.has(kind), kind);
});

test("nazwy końców są czytelne także na małym ekranie", () => {
  for (const variants of Object.values(routes.days).flatMap(Object.values)) {
    const patterns = variants.map((id) => routes.patterns[id]);
    const { labels, width, height } = endpointLabels(patterns, mapBounds(patterns, 320, 360));
    const names = patterns.flatMap(({ stops }) => [stops[0][0], stops.at(-1)[0]]);
    assert.deepEqual(labels.map(({ name }) => name), [...new Set(names)]);
    for (const [index, label] of labels.entries()) {
      assert.ok(label.left >= 0 && label.left + width <= 320);
      assert.ok(label.top >= 0 && label.top + height <= 360);
      assert.ok(labels.slice(0, index).every((other) =>
        Math.abs(other.left - label.left) >= width || Math.abs(other.top - label.top) >= height));
    }
  }
});
