import { useState } from "react";
import type { compare, Metric, Model, PanelData } from "./metrics";

export const COLORS: Record<Model, string> = {
  schedule: "var(--agh-black)",
  m3: "var(--agh-green)",
  no_chains: "#3057bc",
  no_u: "#8546a4",
  ar: "#ab5412",
  empirical: "var(--agh-red)",
};

export const DASHES: Partial<Record<Model, string>> = {
  schedule: "5 4",
  no_u: "8 4",
  ar: "2 4",
  empirical: "8 3 2 3",
};

export const shortDate = (day: string) => day.slice(8) + "." + day.slice(5, 7);
export const seconds = new Intl.NumberFormat("pl-PL", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

type Props = {
  result: ReturnType<typeof compare>;
  models: PanelData["models"];
  visible: Model[];
  metric: Metric;
  date: string;
};

export function Chart({ result, models, visible, metric, date }: Props) {
  const [activeDay, setActiveDay] = useState<number | null>(null);
  const series = result.series.filter((item) => visible.includes(item.model));
  const values = series.flatMap(({ points }) => points.flatMap(({ score }) => score ? [score[metric]] : []));
  if (!values.length) return <p className="empty">Brak wyników dla wybranej linii i grupy dób.</p>;

  const width = 640;
  const height = 282;
  const left = 53;
  const right = width - 28;
  const top = 22;
  const bottom = height - 34;
  const step = Math.max(10, Math.ceil(Math.max(...values) / 40) * 10);
  const x = (index: number) => left + 12 + index * (right - left - 24) / Math.max(1, result.days.length - 1);
  const y = (value: number) => bottom - value / (step * 4) * (bottom - top);
  const selected = result.days.indexOf(date);
  const tooltipAnchor = activeDay === null ? 0 : 100 * x(activeDay) / width;
  return (
    <>
      <div className="chart-scroll">
        <svg viewBox={`0 0 ${width} ${height}`} className="graph" role="img" aria-labelledby="graph-title graph-desc"
          onPointerLeave={(event) => { if (event.pointerType !== "touch") setActiveDay(null); }}>
          <title id="graph-title">{metric.toUpperCase()} w kolejnych dobach, w sekundach</title>
          <desc id="graph-desc">Przerwy na wykresie oznaczają dni bez danych. Dokładne wartości są w tabeli pod wykresem.</desc>
          {selected >= 0 && <rect x={x(selected) - 12} y={top} width={24} height={bottom - top} rx={4} className="selected-day-band" />}
          {[0, 1, 2, 3, 4].map((tick) => (
            <g key={tick}>
              <line x1={left} x2={right} y1={y(tick * step)} y2={y(tick * step)} className="grid-line" />
              <text x={left - 9} y={y(tick * step) + 4} textAnchor="end" className="axis-label">{tick * step}</text>
            </g>
          ))}
          {result.days.map((day, index) => (
            <text key={day} x={x(index)} y={bottom + 24} textAnchor="middle" className={
              day === date ? "axis-label selected-day" : index % 2 === 1 ? "axis-label optional-day" : "axis-label"
            }>{shortDate(day)}</text>
          ))}
          {activeDay !== null && <line x1={x(activeDay)} x2={x(activeDay)} y1={top} y2={bottom} className="hover-guide" />}
          {series.map(({ model, points }) => {
            const path = points.map(({ score }, index) => score
              ? `${points[index - 1]?.score ? "L" : "M"} ${x(index)} ${y(score[metric])}`
              : "").join(" ");
            return (
              <g key={model} stroke={COLORS[model]}>
                <path d={path} fill="none" strokeWidth={2} strokeDasharray={DASHES[model]} />
                {points.map(({ day, score }, index) => score && (
                  <circle key={day} cx={x(index)} cy={y(score[metric])} r={day === date || index === activeDay ? 5 : 3} fill="white" strokeWidth={2} />
                ))}
              </g>
            );
          })}
          {result.days.map((day, index) => {
            const hitLeft = index === 0 ? left : (x(index - 1) + x(index)) / 2;
            const hitRight = index === result.days.length - 1 ? right : (x(index) + x(index + 1)) / 2;
            return <rect key={day} x={hitLeft} y={top} width={hitRight - hitLeft} height={bottom - top}
              className="chart-hit" fill="transparent" aria-hidden="true"
              onPointerEnter={(event) => { if (event.pointerType !== "touch") setActiveDay(index); }}
              onPointerUp={(event) => {
                if (event.pointerType === "touch") setActiveDay((current) => current === index ? null : index);
              }} />;
          })}
        </svg>
        {activeDay !== null && (
          <div className="chart-tooltip" aria-hidden="true" style={{
            left: tooltipAnchor < 50
              ? `min(calc(${tooltipAnchor}% + 12px), max(0px, calc(100% - 20rem)))`
              : `max(0px, calc(${tooltipAnchor}% - 20rem - 12px))`,
          }}>
            <div className="tooltip-heading">
              <strong>{shortDate(result.days[activeDay])}</strong>
              <span>{metric.toUpperCase()}</span>
            </div>
            <dl>
              {series.map(({ model, points }) => {
                const score = points[activeDay].score;
                return <div key={model}>
                  <dt><i style={{ background: COLORS[model] }} />{models[model]}</dt>
                  <dd>{score ? `${seconds.format(score[metric])} s` : "Brak danych"}</dd>
                </div>;
              })}
            </dl>
          </div>
        )}
      </div>
      <details>
        <summary>Dokładne wartości dla każdej doby</summary>
        <div className="table-scroll daily-table">
          <table>
            <thead>
              <tr><th scope="col">Doba</th><th scope="col">Przyjazdy GPS</th>
                {series.map(({ model }) => <th key={model} scope="col">{models[model]}</th>)}
              </tr>
            </thead>
            <tbody>
              {result.days.map((day, index) => (
                <tr key={day} className={day === date ? "selected-row" : ""}>
                  <th scope="row">{shortDate(day)}</th>
                  <td>{series[0]?.points[index].score?.n.toLocaleString("pl-PL") ?? "–"}</td>
                  {series.map(({ model, points }) => {
                    const score = points[index].score;
                    return <td key={model}>{score ? seconds.format(score[metric]) : "–"}</td>;
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
