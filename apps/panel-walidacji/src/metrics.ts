export const MODEL_IDS = ["schedule", "m3", "no_chains", "no_u", "ar", "empirical"] as const;
export type Model = (typeof MODEL_IDS)[number];

export const DAY_TYPES = {
  weekday: "Dni robocze",
  weekend: "Weekendy",
  special_test: "Doby nietypowe",
} as const;

type DayType = keyof typeof DAY_TYPES;
export type Group = "ordinary_test" | DayType;
export type Metric = "rmse" | "mae";

type Row = {
  service_date: string;
  day_type: DayType;
  route_id: string;
  variant: Model;
  n: number;
  sum_abs_s: number;
  sum_sq_s2: number;
};

export type PanelData = {
  schema_version: 1;
  test_summary_sha256: string;
  replications: number;
  days: Record<string, DayType>;
  models: Record<Model, string>;
  rows: Row[];
};

type Sums = { n: number; absolute: number; squared: number };
type Score = { n: number; rmse: number; mae: number };

export function readPanelData(raw: unknown): PanelData {
  const data = raw as Partial<PanelData> | null;
  if (
    data?.schema_version !== 1 ||
    !/^[a-f0-9]{64}$/.test(data.test_summary_sha256 ?? "") ||
    !Number.isSafeInteger(data.replications) || data.replications! < 1 ||
    !data.days || !Object.keys(data.days).length ||
    !Object.entries(data.days).every(([date, type]) =>
      /^\d{4}-\d{2}-\d{2}$/.test(date) && Object.hasOwn(DAY_TYPES, type)) ||
    !data.models || !MODEL_IDS.every((model) => typeof data.models?.[model] === "string") ||
    !Array.isArray(data.rows) || !data.rows.length
  ) {
    throw new Error("Nieprawidłowy format wyników TEST.");
  }

  const samples = new Map<string, { n: number; models: Set<Model> }>();
  const coveredDays = new Set<string>();
  for (const row of data.rows) {
    if (
      !row || !Object.hasOwn(data.days, row.service_date) ||
      data.days[row.service_date] !== row.day_type ||
      typeof row.route_id !== "string" || !row.route_id ||
      !MODEL_IDS.includes(row.variant) ||
      !Number.isSafeInteger(row.n) || row.n < 1 ||
      ![row.sum_abs_s, row.sum_sq_s2].every((sum) => Number.isFinite(sum) && sum >= 0)
    ) {
      throw new Error("Nieprawidłowy wynik dla linii i doby.");
    }
    const key = JSON.stringify([row.service_date, row.route_id]);
    const sample = samples.get(key) ?? { n: row.n, models: new Set<Model>() };
    if (sample.n !== row.n || sample.models.has(row.variant)) {
      throw new Error("Modele muszą mieć wyniki dla tej samej próby.");
    }
    sample.models.add(row.variant);
    samples.set(key, sample);
    coveredDays.add(row.service_date);
  }
  if (coveredDays.size !== Object.keys(data.days).length ||
      Array.from(samples.values()).some((sample) => sample.models.size !== MODEL_IDS.length)) {
    throw new Error("Brakuje wyników dla części dób lub modeli.");
  }
  return data as PanelData;
}

export function datesForGroup(data: PanelData, group: Group): string[] {
  return Object.keys(data.days).filter((day) => group === "ordinary_test"
    ? data.days[day] !== "special_test"
    : data.days[day] === group).sort();
}

function blank(): Sums {
  return { n: 0, absolute: 0, squared: 0 };
}

function add(target: Sums, source: Sums) {
  target.n += source.n;
  target.absolute += source.absolute;
  target.squared += source.squared;
}

function score(sums: Sums): Score {
  return { n: sums.n, rmse: Math.sqrt(sums.squared / sums.n), mae: sums.absolute / sums.n };
}

export function compare(data: PanelData, route: string, group: Group, date = "") {
  const days = datesForGroup(data, group);
  const byDay = new Map(days.map((day) => [day, new Map<Model, Sums>()]));
  for (const row of data.rows) {
    const bucket = byDay.get(row.service_date);
    if (!bucket || (route && route !== row.route_id)) continue;
    const sums = bucket.get(row.variant) ?? blank();
    add(sums, { n: row.n, absolute: row.sum_abs_s, squared: row.sum_sq_s2 });
    bucket.set(row.variant, sums);
  }

  const series = MODEL_IDS.map((model) => ({
    model,
    points: days.map((day) => {
      const sums = byDay.get(day)?.get(model);
      return { day, score: sums ? score(sums) : null };
    }),
  }));

  const scores = series.flatMap(({ model, points }) => {
    const selected = points.filter((point) => !date || date === point.day);
    const available = selected.flatMap((point) => point.score ? [point.score] : []);
    if (!available.length) return [];
    const total = selected.reduce((acc, { day }) => {
      const sums = byDay.get(day)?.get(model);
      if (sums) add(acc, sums);
      return acc;
    }, blank());

    // Sieć: równa waga dób. Linia: równa waga przyjazdów.
    const metrics = route ? score(total) : {
      n: total.n,
      rmse: available.reduce((sum, item) => sum + item.rmse, 0) / available.length,
      mae: available.reduce((sum, item) => sum + item.mae, 0) / available.length,
    };
    return [{ model, ...metrics, days: available.length }];
  }).sort((a, b) => a.rmse - b.rmse);

  const schedule = scores.find((item) => item.model === "schedule");
  return {
    days,
    series,
    n: schedule?.n ?? 0,
    coveredDays: schedule?.days ?? 0,
    scores: scores.map((item) => ({ ...item, delta: item.rmse - schedule!.rmse })),
  };
}
