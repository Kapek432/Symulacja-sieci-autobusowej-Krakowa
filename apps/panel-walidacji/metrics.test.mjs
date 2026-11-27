import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import test from "node:test";
import { compare, readPanelData } from "./src/metrics.ts";

function file(name) {
  return readFileSync(new URL(`../../docs/benchmarks/final-v1/${name}`, import.meta.url), "utf8");
}

function csv(name) {
  const [header, ...rows] = file(name).trim().split(/\r?\n/);
  return rows.map((row) =>
    Object.fromEntries(row.split(",").map((value, i) => [header.split(",")[i], value])),
  );
}

function close(actual, expected) {
  assert.ok(Math.abs(actual - Number(expected)) < 1e-6, `${actual} vs ${expected}`);
}

const raw = JSON.parse(file("test-panel.json"));
const data = readPanelData(raw);

test("sieć odtwarza MAE, RMSE, liczbę przyjazdów i liczbę dób w czterech grupach", () => {
  for (const row of csv("test-metrics.csv")) {
    const selected = compare(data, "", row.group);
    const model = selected.scores.find((score) => score.model === row.variant);
    assert.equal(selected.n, Number(row.n_arrivals));
    assert.equal(selected.coveredDays, Number(row.n_days));
    close(model.rmse, row.mean_daily_rmse_s);
    close(model.mae, row.mean_daily_mae_s);
  }
});

test("RMSE każdej linii i modelu odtwarza ranking zwykłych dób", () => {
  const reports = new Map();
  for (const row of csv("test-line-rmse.csv")) {
    if (!reports.has(row.route_id)) reports.set(row.route_id, compare(data, row.route_id, "ordinary_test"));
    const selected = reports.get(row.route_id);
    const model = selected.scores.find((score) => score.model === row.variant);
    assert.equal(selected.n, Number(row.n));
    close(model.rmse, row.rmse_s);
  }
});

test("wybór niedostępnej doby nie zmienia braku GPS w błąd równy zero", () => {
  const { route_id } = data.rows.find((row) => row.day_type === "weekday" &&
    compare(data, row.route_id, "ordinary_test").series[0].points.some((point) => !point.score));
  const whole = compare(data, route_id, "ordinary_test");
  const { day } = whole.series[0].points.find(({ score }) => !score);
  const selected = compare(data, route_id, "ordinary_test", day);
  assert.equal(selected.n, 0);
  assert.deepEqual(selected.scores, []);
  assert.deepEqual(selected.series, whole.series);
});

test("odrzuca duplikat i nierówną próbę", () => {
  assert.throws(() => readPanelData({ ...raw, rows: [...raw.rows, raw.rows[0]] }), /próby/);
  const [first, ...rest] = raw.rows;
  assert.throws(() => readPanelData({ ...raw, rows: [{ ...first, n: first.n + 1 }, ...rest] }), /próby/);
  assert.throws(() => readPanelData({ ...raw, rows: rest }), /Brakuje/);
});
