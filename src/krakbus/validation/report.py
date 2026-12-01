"""Przenośny eksport zweryfikowanych wyników bez mieszania kohort."""

import json
import tempfile
from html import escape
from importlib.util import find_spec
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition
from krakbus.validation.protocol import Protocol
from krakbus.validation.report_loops import loop_curves, render_loops
from krakbus.validation.report_map import map_cells, render_maps
from krakbus.validation.report_marey import render_marey


def _metric_plots(summary, root, prefix, *, variant_labels=None):
    variant_labels = variant_labels or {}
    selected = summary.loc[summary.comparison.eq("absolute")]
    plots = []
    for (cohort, metric), group in selected.groupby(["cohort", "metric"], sort=True):
        # Każda grupa ma osobny wykres z opisowymi przedziałami niepewności.
        fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
        routes = sorted(group.route_id.unique())
        for index, (variant, values) in enumerate(group.groupby("variant", sort=True)):
            x = np.array([routes.index(r) for r in values.route_id], dtype=float)
            x += (index - (group.variant.nunique() - 1) / 2) * 0.08
            ax.errorbar(
                x,
                values.value,
                yerr=[
                    np.maximum(0, values.value - values.ci_low),
                    np.maximum(0, values.ci_high - values.value),
                ],
                fmt="o",
                capsize=2,
                label=variant_labels.get(variant, variant),
            )
        ax.set_xticks(
            range(len(routes)), routes, rotation=45 if len(routes) > 10 else 0
        )
        ax.set_title(f"{cohort}: {metric} (średnia dni i opisowe CI)")
        ax.set_xlabel("Linia / para linii")
        ax.set_ylabel(metric)
        ax.grid(alpha=0.2)
        ax.legend(fontsize=7)
        name = f"figures/{prefix}-{cohort}-{metric}.png"
        (root / name).parent.mkdir(exist_ok=True)
        fig.savefig(root / name, dpi=150)
        plt.close(fig)
        plots.append(name)
    return plots


def _profile_plots(frame, column, root, *, variant_labels=None):
    variant_labels = variant_labels or {}
    plots = []
    for (cohort, route), group in frame.groupby(["cohort", "route_id"], sort=True):
        fig, ax = plt.subplots(figsize=(9, 4), layout="constrained")
        # Najpierw uśredniamy powtórzenia w każdej dobie, potem nadajemy dobom równe wagi.
        daily = group.groupby(
            ["service_date", "variant", "source", column], as_index=False
        ).sigma_e_s.mean()
        average = daily.groupby(
            ["variant", "source", column], as_index=False
        ).sigma_e_s.mean()
        observed_drawn = False
        for (variant, source), part in average.groupby(
            ["variant", "source"], sort=True
        ):
            if source == "observed":
                if observed_drawn:
                    continue
                observed_drawn = True
            ax.plot(
                part[column],
                part.sigma_e_s,
                marker=".",
                label="obs"
                if source == "observed"
                else variant_labels.get(variant, variant),
            )
        ax.set_title(f"{cohort}, linia {route}")
        ax.set_xlabel(column)
        ax.set_ylabel("σ błędu odstępu [s]")
        ax.grid(alpha=0.2)
        ax.legend(fontsize=7)
        name = f"figures/{cohort}-{route}-{column}.png"
        (root / name).parent.mkdir(exist_ok=True)
        fig.savefig(root / name, dpi=150)
        plt.close(fig)
        plots.append(name)
    return plots


def render_report(run: Path, output: Path) -> Path:
    """Tworzy niezmienny raport walidacji z kontrolą pochodzenia plików.

    Args:
        run: Katalog ukończonego uruchomienia walidacji.
        output: Docelowy katalog artefaktu lub plik wynikowy.

    Returns:
        Katalog migawki raportu z tabelami i wykresami.
    """
    manifest = run / "run.json"
    if not manifest.is_file() or not completed_partition(run, "audit"):
        raise ValueError("niekompletny run: brak audytu")
    parts = [
        name
        for name in ("compare", "conditional", "blocks")
        if completed_partition(run, name)
    ]
    if not parts or not any(p in parts for p in ("compare", "blocks")):
        raise ValueError("niekompletny run: brak zakończonej oceny")
    record = json.loads(manifest.read_text())
    protocols = record["identity"]["protocol"]
    if "m3_known_day" in protocols.get("variants", []) and "conditional" not in parts:
        raise ValueError("niekompletny run: brak diagnostyki warunkowej")
    cohorts = pd.DataFrame(
        [
            {
                "cohort": name,
                "n_days": len(days),
                "status": "available" if days else "unavailable",
            }
            for name, days in protocols["cohorts"]
        ]
    )
    sources = {"run.json": manifest}
    checks = {"run.json": sha256(manifest)}
    for path in (ROOT / "src/krakbus/validation").glob("report*.py"):
        name = "renderer/" + path.name
        sources[name] = path
        checks[name] = sha256(path)
    tables = {"cohorts.parquet": cohorts}
    with tempfile.TemporaryDirectory(prefix="m4-report-") as folder:
        staging = Path(folder)
        cohorts.to_csv(staging / "cohorts.csv", index=False)
        sources["cohorts.csv"] = staging / "cohorts.csv"
        links, plots = ["cohorts.csv"], []
        for part in ("audit", *parts):
            path = run / "partitions" / part
            checked = verify_snapshot(path)
            name = f"provenance/{part}-snapshot.json"
            sources[name] = path / "snapshot.json"
            checks[name] = sha256(path / "snapshot.json")
            for name in checked["files"]:
                if not name.endswith(".parquet") or "/" in name:
                    continue
                frame = pd.read_parquet(path / name)
                if "service_date" in frame and "cohort" not in frame:
                    day_cohort = {
                        day: cohort
                        for cohort, days in protocols["cohorts"]
                        for day in days
                    }
                    frame = frame.assign(cohort=frame.service_date.map(day_cohort))
                destination = f"{part}/{Path(name).stem}.csv"
                (staging / part).mkdir(exist_ok=True)
                frame.to_csv(staging / destination, index=False)
                sources[destination] = staging / destination
                tables[f"{part}/{name}"] = frame
                links.append(destination)
                if name == "summary.parquet" and not frame.empty:
                    plots.extend(_metric_plots(frame, staging, part))
                if (
                    part == "compare"
                    and name in ("positions.parquet", "hours.parquet")
                    and not frame.empty
                ):
                    plots.extend(
                        _profile_plots(
                            frame,
                            "hour" if name.startswith("hours") else "position_bin",
                            staging,
                        )
                    )
                if name == "loops.parquet" and not frame.empty:
                    curves = loop_curves(frame)
                    tables[f"{part}/loop-curves.parquet"] = curves
                    destination = f"{part}/loop-curves.csv"
                    curves.to_csv(staging / destination, index=False)
                    sources[destination] = staging / destination
                    links.append(destination)
                    if part != "blocks":
                        plots.extend(render_loops(curves, staging, part))
        audit = run / "partitions/audit"
        maps = []
        if (audit / "stops.parquet").is_file() and completed_partition(run, "predict"):
            stops = pd.read_parquet(audit / "stops.parquet")
            predictions = pd.read_parquet(run / "partitions/predict/events.parquet")
            predictions = predictions.loc[predictions.variant.eq("m3")]
            if not predictions.empty and not stops.empty:
                raw = protocols.copy()
                raw["cohorts"] = tuple((k, tuple(v)) for k, v in raw["cohorts"])
                protocol = Protocol(**raw)
                cells = map_cells(
                    pd.read_parquet(audit / "plan.parquet"),
                    pd.read_parquet(audit / "observed.parquet"),
                    predictions,
                    protocol,
                )
                tables["map-cells.parquet"] = cells
                cells.to_csv(staging / "map-cells.csv", index=False)
                sources["map-cells.csv"] = staging / "map-cells.csv"
                links.append("map-cells.csv")
                if find_spec("pydeck") is not None:
                    maps = render_maps(cells, stops, staging)
                plots.extend(render_marey(audit, predictions, stops, staging))
                sources["provenance/predict-snapshot.json"] = (
                    run / "partitions/predict/snapshot.json"
                )
        for name in plots + maps:
            sources[name] = staging / name
        html = """<!doctype html><html lang="pl"><meta charset="utf-8"><title>Walidacja M4</title>
<style>body{font:16px system-ui;max-width:1100px;margin:2em auto;padding:0 1em}img{max-width:100%}li{margin:.35em}</style>
<h1>Walidacja M4</h1><p>Każda kohorta jest oceniana osobno. Przedziały bootstrapu
losują dni; przy mniej niż pięciu dniach są opisowe. Replikacje mierzą zmienność
Monte Carlo, nie zwiększają liczby niezależnych dni. Korelacja nie dowodzi przyczynowości.</p>"""
        html += cohorts.to_html(index=False)
        if maps:
            html += "<h2>Mapa przyrostów opóźnienia: sim − obs</h2><p>Niebieski: model zaniża, czerwony: zawyża. Skala ±120 s. Okno to indeks od północy GTFS. Dane osadzone w HTML; biblioteka JS wymaga internetu.</p><select onchange=\"document.getElementById('map').src=this.value\">"
            html += "".join(
                f'<option value="{escape(name)}">{escape(name)}</option>'
                for name in maps
            )
            html += f'</select><iframe id="map" src="{escape(maps[0])}" width="100%" height="650"></iframe>'
        else:
            html += "<p>Mapa niedostępna: wymagane pydeck (grupa visualization), predykcje m3 i zapisana geometria przystanków.</p>"
        html += (
            "<h2>Tabele źródłowe</h2><ul>"
            + "".join(
                f'<li><a href="{escape(name)}">{escape(name)}</a></li>'
                for name in links
            )
            + "</ul>"
        )
        html += "".join(
            f'<img src="{escape(name)}" alt="{escape(name)}">' for name in plots
        )
        (staging / "index.html").write_text(html + "</html>")
        sources["index.html"] = staging / "index.html"
        return create_snapshot(
            output.parent,
            output.name,
            {"source_run_sha256": checks["run.json"], "kind": "validation-report"},
            tables,
            sources,
            expected_sources=checks,
        )
