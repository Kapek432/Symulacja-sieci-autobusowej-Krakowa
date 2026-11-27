import { useEffect, useMemo, useRef, useState } from "react";
import { shortDate } from "./Chart";
import { endpointLabels, mapBounds, mapSelection } from "./mapData";
import type { Basemap, RouteData, RoutePattern, Stop } from "./mapData";
import basemapUrl from "../../../docs/benchmarks/final-v1/panel-basemap.json?url";
import routesUrl from "../../../docs/benchmarks/final-v1/test-route-map.json?url";

type MapData = { basemap: Basemap; routes: RouteData };
let mapRequest: Promise<MapData> | undefined;

async function fetchMap<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Nie udało się wczytać mapy.");
  return response.json();
}

function loadMap() {
  mapRequest ??= Promise.all([fetchMap<Basemap>(basemapUrl), fetchMap<RouteData>(routesUrl)])
    .then(([basemap, routes]) => {
      if (basemap.schema_version !== 1 || routes.schema_version !== 1) throw new Error("Nieznany format mapy.");
      return { basemap, routes };
    })
    .catch((error: unknown) => {
      mapRequest = undefined;
      throw error;
    });
  return mapRequest;
}

const directions = ["var(--agh-green)", "var(--agh-red)"];

function path(line: number[]) {
  return line.length ? "M" + line.join(" ") : "";
}

function directionName({ stops }: RoutePattern) {
  return stops[0][0] + " → " + stops[stops.length - 1][0];
}

function MapDrawing({ patterns, basemap }: { patterns: RoutePattern[]; basemap: Basemap }) {
  const container = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ width: 900, height: 400 });
  const [hidden, setHidden] = useState<number[]>([]);
  const [stop, setStop] = useState<{ key: string; value: Stop } | null>(null);
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect;
      if (width && height) setSize({ width, height });
    });
    if (container.current) observer.observe(container.current);
    return () => observer.disconnect();
  }, []);

  const shown = patterns.map((pattern, index) => ({ pattern, index })).filter(({ index }) => !hidden.includes(index));
  const box = mapBounds(patterns, size.width, size.height);
  const endpoints = endpointLabels(shown.map(({ pattern }) => pattern), box);
  const background = useMemo(() => {
    const layers = { road: "", "water-area": "", water: "", boundary: "" };
    for (const [kind, line] of basemap.lines) layers[kind] += path(line);
    return layers;
  }, [basemap]);
  const [west, north, east, south] = basemap.bounds;
  const partial = shown.some(({ pattern }) => pattern.line.some((coordinate, index) =>
    index % 2 ? coordinate < north || coordinate > south : coordinate < west || coordinate > east));
  const tipX = stop ? (stop.value[1] - box.x) / box.width * 100 : 0;
  const tipY = stop ? (stop.value[2] - box.y) / box.height * 100 : 0;

  return (
    <>
      <div className="legend map-directions" role="group" aria-label="Kierunki na mapie">
        {patterns.map((pattern, index) => (
          <button key={index} type="button" aria-pressed={!hidden.includes(index)}
            disabled={shown.length === 1 && !hidden.includes(index)}
            onClick={() => {
              setStop(null);
              setHidden((current) => current.includes(index) ? current.filter((id) => id !== index) : [...current, index]);
            }}>
            <svg aria-hidden="true" width="22" height="12">
              <line x1="1" x2="21" y1="6" y2="6" stroke={directions[index % directions.length]} strokeWidth="3" strokeDasharray={index % 2 ? "5 3" : undefined} />
            </svg>
            {directionName(pattern)}
          </button>
        ))}
      </div>
      <div className="route-map" ref={container}>
        <svg className="route-map-svg" viewBox={`${box.x} ${box.y} ${box.width} ${box.height}`}
          role="img" aria-label="Trasa i przystanki wybranej linii. Lista przystanków znajduje się pod mapą."
          onPointerLeave={(event) => { if (event.pointerType !== "touch") setStop(null); }}>
          {Object.entries(background).map(([kind, drawing]) => (
            <path key={kind} d={drawing} fill="none" vectorEffect="non-scaling-stroke" className={`map-${kind}`} />
          ))}
          {shown.map(({ pattern, index }) => (
            <path key={index} d={path(pattern.line)} fill="none" stroke={directions[index % directions.length]}
              strokeWidth="3.5" strokeDasharray={index % 2 ? "6 3" : undefined} vectorEffect="non-scaling-stroke" />
          ))}
          {endpoints.labels.map(({ name, x, y, left, top }) => (
            <line key={name}
              x1={box.x + x * box.scale} y1={box.y + y * box.scale}
              x2={box.x + (left + endpoints.width / 2) * box.scale}
              y2={box.y + (top + endpoints.height / 2) * box.scale}
              className="map-endpoint-line" vectorEffect="non-scaling-stroke" />
          ))}
          {shown.flatMap(({ pattern, index }) => pattern.stops.map((value, position) => {
            const [, x, y] = value;
            const key = `${index}-${position}`;
            const active = stop?.key === key;
            const endpoint = position === 0 || position === pattern.stops.length - 1;
            const color = directions[index % directions.length];
            return <g key={key} className="map-stop"
              onPointerEnter={(event) => { if (event.pointerType !== "touch") setStop({ key, value }); }}
              onPointerLeave={(event) => { if (event.pointerType !== "touch") setStop((current) => current?.key === key ? null : current); }}
              onPointerUp={(event) => { if (event.pointerType === "touch") setStop((current) => current?.key === key ? null : { key, value }); }}>
              <circle cx={x} cy={y} r={(active ? 5 : endpoint ? 4.2 : 2.7) * box.scale}
                fill={active ? color : "white"} stroke={color} strokeWidth="1.5" vectorEffect="non-scaling-stroke" />
              <circle cx={x} cy={y} r={7 * box.scale} fill="transparent" />
            </g>;
          }))}
        </svg>
        {endpoints.labels.map(({ name, left, top }) => (
          <div key={name} className="map-endpoint" aria-hidden="true"
            style={{ left, top, width: endpoints.width, height: endpoints.height }}>
            <span>{name}</span>
          </div>
        ))}
        {stop && <span className="map-tooltip" aria-hidden="true" style={{
          left: `clamp(min(8rem, 50%), ${tipX}%, max(50%, calc(100% - 8rem)))`,
          top: `${tipY}%`,
          transform: tipY < 20 ? "translate(-50%, 12px)" : "translate(-50%, calc(-100% - 12px))",
        }}>{stop.value[0]}</span>}
      </div>
      <p className="map-source">
        Przebieg i przystanki: GTFS Kraków. Podkład: <a href="https://www.openstreetmap.org/copyright">{basemap.attribution}</a> · <a href={basemap.license}>ODbL</a>.
        {partial && " Podkład obejmuje Kraków i najbliższe okolice. Trasa jest widoczna także poza jego zasięgiem."}
      </p>
      <details>
        <summary>Lista przystanków</summary>
        <div className="map-stop-lists">
          {shown.map(({ pattern, index }) => (
            <div key={index}>
              <h3>{directionName(pattern)}</h3>
              <ol>{pattern.stops.map(([name], position) => <li key={position}>{name}</li>)}</ol>
            </div>
          ))}
        </div>
      </details>
    </>
  );
}

export function RouteMap({ route, date, days, testSha }: { route: string; date: string; days: string[]; testSha: string }) {
  const [data, setData] = useState<MapData>();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    loadMap().then((value) => {
      if (active) setData(value);
    }).catch(() => {
      if (active) setFailed(true);
    });
    return () => { active = false; };
  }, []);
  const match = data?.routes.test_summary_sha256 === testSha;
  const selected = data && match ? mapSelection(data.routes, route, days, date) : null;
  return (
    <section className="card route-card" id="route-map" aria-labelledby="route-map-title">
      <h2 id="route-map-title">Trasa linii {route}</h2>
      {failed || (data && !match) ? <p role="status" className="empty">Nie udało się wczytać mapy zgodnej z wynikami TEST.</p>
        : !data ? <p role="status" className="subtle">Wczytywanie mapy…</p>
        : !selected ? <p className="empty">Brak planowych kursów tej linii w wybranym zakresie.</p>
        : <>
          <p className="subtle">
            {date ? "Rozkład z " : "Typowy przebieg w wybranym okresie. Rozkład z "}
            {shortDate(selected.day)}.{selected.day.slice(0, 4)}. W każdym kierunku pokazano wariant z największą liczbą kursów.
          </p>
          <MapDrawing key={`${route}:${selected.day}`} patterns={selected.patterns} basemap={data.basemap} />
        </>}
    </section>
  );
}
