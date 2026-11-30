import { useState } from "react";
import gorkaMap from "../../../docs/figures/gorka-narodowa/gorka-trasy.png";
import arenaMap from "../../../docs/figures/s6/wybrana-trasa.png";
import libertowMap from "../../../docs/figures/unity-demo/libertow.png";
import { EXPERIMENTS, repository } from "./experiments";
import type { Comparison, Experiment } from "./experiments";

const categories = [...new Set(EXPERIMENTS.map((experiment) => experiment.category))];
const number = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 1 });
const images = {
  gorka: { url: gorkaMap, alt: "Dwa przebiegi od Górki Narodowej przez Park Wodny, do Mistrzejowic i dworca Czyżyny." },
  arena: { url: arenaMap, alt: "Schemat planowanej linii przez Miasteczko AGH do Areny w obu kierunkach." },
  libertow: { url: libertowMap, alt: "Proponowana linia przez Libertów w scenie Unity, od Borku Fałęckiego do Czerwonych Maków." },
};

export function experimentLink(id: string) {
  return `#eksperymenty/${id}`;
}

function BarComparison({ comparison }: { comparison: Comparison }) {
  const scale = comparison.scale ?? Math.max(...comparison.bars.map((bar) => bar.value), 1);
  return (
    <figure className="experiment-comparison">
      <figcaption>{comparison.title}</figcaption>
      <ul className="experiment-bars">
        {comparison.bars.map((bar) => (
          <li key={bar.label}>
            <div className="experiment-bar-label">
              <span>{bar.label}</span>
              <strong>{number.format(bar.value)}{comparison.unit && ` ${comparison.unit}`}</strong>
            </div>
            <div className="experiment-bar-track" aria-hidden="true">
              <span className={bar.baseline ? "reference" : undefined} style={{ width: `${bar.value / scale * 100}%` }} />
            </div>
          </li>
        ))}
      </ul>
    </figure>
  );
}

function ExperimentDetail({ experiment }: { experiment: Experiment }) {
  const [selected, setSelected] = useState(experiment.initial ?? 0);
  const option = experiment.options[selected];
  const image = experiment.image && images[experiment.image];
  return (
    <article className="experiment-detail">
      <h2 className="experiment-title">{experiment.title}</h2>
      <p className="experiment-scope">{experiment.scope}</p>
      <div className="experiment-story">
        <div className="experiment-copy">
          <section>
            <h3>Problem</h3>
            <p>{experiment.problem}</p>
          </section>
          <section className="experiment-origin">
            <h3>Źródło pomysłu</h3>
            <p>{experiment.origin.text}</p>
            {experiment.origin.links && (
              <ul>
                {experiment.origin.links.map(({ title, url }) => (
                  <li key={url}>
                    <a href={url} target={url.startsWith("#") ? undefined : "_blank"} rel="noreferrer">{title}</a>
                  </li>
                ))}
              </ul>
            )}
          </section>
          <section>
            <h3>Co sprawdziliśmy</h3>
            <p>{experiment.approach}</p>
          </section>
          <div className="experiment-controls">
            <span id="experiment-option-label">{experiment.control}</span>
            <div className="experiment-options" role="group" aria-labelledby="experiment-option-label">
              {experiment.options.map(({ label }, index) => (
                <button key={label} type="button" aria-pressed={selected === index} onClick={() => setSelected(index)}>
                  {label}
                </button>
              ))}
            </div>
            {option.context && <p className="experiment-context">{option.context}</p>}
          </div>
        </div>
        {image && (
          <figure className="experiment-map">
            <a href={image.url} target="_blank" rel="noreferrer" aria-label="Powiększ mapę w nowej karcie">
              <img src={image.url} alt={image.alt} />
              <span aria-hidden="true">Powiększ mapę ↗</span>
            </a>
          </figure>
        )}
        {option.comparison && <BarComparison comparison={option.comparison} />}
      </div>
      <dl className="experiment-facts" aria-live="polite">
        {option.facts.map(({ label, value, detail }) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}{detail && <span>{detail}</span>}</dd>
          </div>
        ))}
      </dl>
      <section className="experiment-conclusion">
        <h3>Wniosek dla organizatora</h3>
        <p>{experiment.conclusion}</p>
      </section>
      <details className="experiment-method">
        <summary>Metoda i źródła</summary>
        <p>{experiment.method}</p>
        <ul>
          {experiment.sources.map(({ title, file }) => (
            <li key={file}><a href={repository + file} target="_blank" rel="noreferrer">{title}</a></li>
          ))}
        </ul>
      </details>
    </article>
  );
}

export function ExperimentView({ experiment }: { experiment: Experiment }) {
  return (
    <main className="shell experiment-layout">
      <nav className="experiment-sidebar" aria-label="Studia przypadków">
        {categories.map((category) => (
          <div key={category}>
            <p>{category}</p>
            {EXPERIMENTS.filter((item) => item.category === category).map((item) => (
              <a key={item.id} href={experimentLink(item.id)} aria-current={item.id === experiment.id ? "page" : undefined}>
                {item.name}
              </a>
            ))}
          </div>
        ))}
      </nav>
      <div className="experiment-picker">
        <label htmlFor="experiment-picker">Eksperyment</label>
        <select id="experiment-picker" value={experiment.id} onChange={(event) => { window.location.hash = experimentLink(event.target.value); }}>
          {categories.map((category) => (
            <optgroup key={category} label={category}>
              {EXPERIMENTS.filter((item) => item.category === category).map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </optgroup>
          ))}
        </select>
      </div>
      <ExperimentDetail key={experiment.id} experiment={experiment} />
    </main>
  );
}
