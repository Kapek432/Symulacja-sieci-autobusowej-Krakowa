import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { EXPERIMENTS, experimentFromHash } from "./src/experiments.ts";

test("bezpośrednie adresy wybierają eksperyment i zachowują widok walidacji", () => {
  assert.equal(experimentFromHash(""), null);
  assert.equal(experimentFromHash("#walidacja"), null);
  assert.equal(experimentFromHash("#eksperymenty"), EXPERIMENTS[0]);
  assert.equal(experimentFromHash("#eksperymenty/brak"), EXPERIMENTS[0]);
  assert.equal(new Set(EXPERIMENTS.map(({ id }) => id)).size, 6);
  for (const experiment of EXPERIMENTS) {
    assert.equal(experimentFromHash(`#eksperymenty/${experiment.id}`), experiment);
    assert.ok(experiment.options[experiment.initial ?? 0]);
    assert.ok(experiment.options.every(({ facts }) => facts.length > 0));
    for (const source of experiment.sources) {
      assert.ok(readFileSync(new URL(`../../${source.file}`, import.meta.url), "utf8").length > 0);
    }
  }
});

test("przełącznik dawki pokazuje wyniki wszystkich sześciu lokalizacji z podsumowania", () => {
  const file = new URL("../../docs/benchmarks/final-v1/disruptions-summary.csv", import.meta.url);
  const published = readFileSync(file, "utf8").trim().split(/\r?\n/).slice(1).map(line => line.split(","));
  const experiment = experimentFromHash("#eksperymenty/zaklocenia");
  for (const option of experiment.options) {
    const dose = Number(option.label.match(/\d+/)[0]) * 60;
    const source = published.filter(row => Number(row[1]) === dose);
    assert.equal(option.comparison.bars.length, source.length);
    for (const { label, value } of option.comparison.bars) {
      const matching = source.find(row => row.at(-1) === label.replace(" → ", " -> "));
      assert.ok(matching, label);
      assert.equal(value, Math.round(Number(matching[4]) * 10) / 10);
    }
  }
});

test("każdy przypadek pokazuje pochodzenie pomysłu, a Arena jest propozycją zespołu", () => {
  assert.ok(EXPERIMENTS.every(({ origin }) => origin.text.trim()));
  assert.match(experimentFromHash("#eksperymenty/arena").origin.text, /Pomysł własny zespołu/);
  assert.match(experimentFromHash("#eksperymenty/gorka-narodowa").origin.links[0].title, /76\/Z\/2024/);
  assert.match(experimentFromHash("#eksperymenty/libertow").origin.links[0].title, /85\/2026/);
  for (const { origin } of EXPERIMENTS) {
    for (const { url } of origin.links ?? []) {
      if (url.startsWith("#")) assert.ok(EXPERIMENTS.some(({ id }) => url === `#eksperymenty/${id}`));
      else assert.equal(new URL(url).protocol, "https:");
    }
  }
});
