import { useEffect, useMemo, useState } from "react";
import { Chart, COLORS, DASHES, seconds, shortDate } from "./Chart";
import { ExperimentView } from "./ExperimentView";
import { RouteMap } from "./RouteMap";
import { experimentFromHash } from "./experiments";
import { compare, DAY_TYPES, MODEL_IDS } from "./metrics";
import type { Group, Metric, Model, PanelData } from "./metrics";
import aghLogo from "./agh-logo.jpg";

const descriptions: Record<Model, string> = {
  schedule: "Planowana godzina przyjazdu",
  m3: "Obiegi i wspólne zakłócenia",
  no_chains: "Bez przenoszenia opóźnienia między kursami pojazdu",
  no_u: "Bez wspólnych zakłóceń na odcinku",
  ar: "Uwzględnia wcześniejsze opóźnienie na trasie",
  empirical: "Losuje zmiany opóźnień z danych kalibracyjnych",
};

const groups: Record<Group, string> = { ordinary_test: "Wszystkie zwykłe doby", ...DAY_TYPES };

function delta(value: number) {
  if (Math.abs(value) < 0.005) return seconds.format(0);
  return (value > 0 ? "+" : "") + seconds.format(value);
}

export function App({ data }: { data: PanelData }) {
  const [hash, setHash] = useState(window.location.hash);
  const [route, setRoute] = useState("");
  const [group, setGroup] = useState<Group>("ordinary_test");
  const [date, setDate] = useState("");
  const [metric, setMetric] = useState<Metric>("rmse");
  const [visible, setVisible] = useState<Model[]>([...MODEL_IDS]);
  const routes = useMemo(() => Array.from(new Set(data.rows.map((row) => row.route_id)))
    .sort(new Intl.Collator("pl", { numeric: true }).compare), [data]);
  const result = useMemo(() => compare(data, route, group, date), [data, route, group, date]);
  const title = route ? `Linia ${route}` : "Cała sieć";
  const dateLabel = date ? `${shortDate(date)}.${date.slice(0, 4)}` : groups[group];
  const totalDays = date ? 1 : result.days.length;
  const experiment = experimentFromHash(hash);

  useEffect(() => {
    const syncHash = () => setHash(window.location.hash);
    window.addEventListener("hashchange", syncHash);
    return () => window.removeEventListener("hashchange", syncHash);
  }, []);

  function toggle(model: Model) {
    setVisible((current) => {
      if (!current.includes(model)) return [...current, model];
      return current.length > 1 ? current.filter((item) => item !== model) : current;
    });
  }

  return (
    <>
      <header className="hero">
        <div className="shell">
          <div className="hero-heading">
            <img className="agh-logo" src={aghLogo} alt="Akademia Górniczo-Hutnicza w Krakowie" width={471} height={744} />
            <div>
              <p className="brand">Symulacja sieci autobusowej Krakowa</p>
              <h1>{experiment ? "Eksperymenty" : "Walidacja modeli"}</h1>
              <p className="intro">{experiment ? "Porównanie zmian w rozkładzie, trasach i pracy pojazdów." : "Porównanie modelowanych czasów przyjazdu z obserwacjami GPS."}</p>
            </div>
          </div>
          <nav className="panel-nav" aria-label="Główne widoki">
            <a href="#walidacja" aria-current={!experiment ? "page" : undefined}>Walidacja modeli</a>
            <a href="#eksperymenty" aria-current={experiment ? "page" : undefined}>Eksperymenty</a>
          </nav>
          {!experiment && <div className="filters">
            <div className="filter">
              <label htmlFor="route">Linia</label>
              <select id="route" value={route} onChange={(event) => setRoute(event.target.value)}>
                <option value="">Cała sieć</option>
                {routes.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </div>
            <div className="filter">
              <label htmlFor="group">Rodzaj dnia</label>
              <select id="group" value={group} onChange={(event) => { setGroup(event.target.value as Group); setDate(""); }}>
                {Object.entries(groups).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </div>
            <div className="filter">
              <label htmlFor="date">Doba obsługi</label>
              <select id="date" value={date} onChange={(event) => setDate(event.target.value)}>
                <option value="">Wszystkie doby z tej grupy</option>
                {result.days.map((day) => <option key={day} value={day}>{shortDate(day)}.{day.slice(0, 4)}</option>)}
              </select>
            </div>
          </div>}
        </div>
      </header>
      {experiment ? <ExperimentView experiment={experiment} /> : <main className="shell dashboard">
        <div className="overview" aria-live="polite">
          <div>
            <h2>{title}</h2><span>{dateLabel}</span>
          </div>
          <dl>
            <div><dt>Ocenione przyjazdy GPS</dt><dd>{result.n.toLocaleString("pl-PL")}</dd></div>
            <div><dt>Doby z obserwacjami</dt><dd>{result.coveredDays}<span> / {totalDays}</span></dd></div>
          </dl>
        </div>
        <div className="layout">
          <section className="card" aria-labelledby="table-title">
            <h2 id="table-title">Porównanie modeli</h2>
            <p className="subtle">{route ? "Każdy przyjazd ma taką samą wagę." : "Każda doba ma taką samą wagę."}</p>
            {result.scores.length ? (
              <div className="table-scroll">
                <table className="models">
                  <thead><tr><th scope="col">Model</th><th scope="col">RMSE [s]</th><th scope="col">MAE [s]</th><th scope="col" title="RMSE modelu minus RMSE rozkładu">Δ rozkładu [s]</th></tr></thead>
                  <tbody>
                    {result.scores.map((item) => (
                      <tr key={item.model}>
                        <th scope="row">{data.models[item.model]}<span>{descriptions[item.model]}</span></th>
                        <td className={item.rmse === result.scores[0].rmse ? "best" : ""}>{seconds.format(item.rmse)}</td>
                        <td>{seconds.format(item.mae)}</td>
                        <td>{item.model === "schedule" ? "–" : delta(item.delta)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : <p className="empty">Brak ocenialnych przyjazdów GPS dla wybranego zakresu.</p>}
            <p className="table-note">Ujemna różnica oznacza niższy RMSE względem rozkładu.</p>
          </section>
          <section className="card" aria-labelledby="chart-title">
            <div className="chart-heading">
              <div><h2 id="chart-title">Błąd według doby</h2><p className="subtle">Listopad 2026 · zbiór TEST · wartości w sekundach</p></div>
              <div className="segments" role="group" aria-label="Miara na wykresie">
                {(["rmse", "mae"] as const).map((value) =>
                  <button key={value} type="button" aria-pressed={metric === value} onClick={() => setMetric(value)}>{value.toUpperCase()}</button>)}
              </div>
            </div>
            <div className="legend" role="group" aria-label="Modele na wykresie">
              {MODEL_IDS.map((model) => (
                <button key={model} type="button" aria-pressed={visible.includes(model)} onClick={() => toggle(model)} disabled={visible.length === 1 && visible.includes(model)}>
                  <svg aria-hidden="true" width="18" height="10"><line x1="1" x2="17" y1="5" y2="5" stroke={COLORS[model]} strokeWidth="2" strokeDasharray={DASHES[model]} /></svg>
                  {data.models[model]}
                </button>
              ))}
            </div>
            <Chart key={`${route}:${group}`} result={result} models={data.models} visible={visible} metric={metric} date={date} />
          </section>
        </div>
        {route && <RouteMap route={route} date={date} days={result.days} testSha={data.test_summary_sha256} />}
      </main>}
    </>
  );
}
