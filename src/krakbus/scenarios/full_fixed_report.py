"""Kompletność, sparowana niepewność i opis granic empirycznych pełnego C4."""

import argparse
import json
from html import escape
from itertools import pairwise
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.scenarios.threshold_report import summarize_grid
from krakbus.validation.artifacts import completed_partition, write_partition


def transition_summary(metrics, raw):
    """Oddziela opis największego spadku siatki od empirycznego wygaszenia.

    Args:
        metrics: Pełne metryki shock z dniami i sparowanymi replikacjami.
        raw: Zamrożony projekt dni, N, mnożników i ustawień bootstrapu.

    Returns:
        Dwie ramki: granice/ograniczenia wygaszenia i sąsiednie różnice z
        jednoczesnym pasmem 95% w obrębie jednej krzywej. NaN granicy oznacza >max(m).

    Raises:
        ValueError: Brak dnia/replikacji, duplikaty lub niefinitywne kluczowe miary.
    """
    main = metrics.loc[
        metrics.threshold_s.eq(raw["affected_threshold_s"])
        & metrics.amplitude_s.gt(0)
        & metrics.metric.isin(["affected_fraction", "indirect_affected"])
    ]
    factors = sorted(raw["layover_factors"])
    expected = pd.MultiIndex.from_product(
        [raw["days"], range(raw["replications"])], names=["service_date", "replication"]
    )
    bootstrap = raw["bootstrap"]
    draws = np.random.default_rng(bootstrap["seed"]).integers(
        0, raw["replications"], (bootstrap["resamples"], raw["replications"])
    )
    alpha = 1 - bootstrap["confidence"]
    records, bands = [], []
    for (scope, source, amplitude), part in main.groupby(
        ["scope", "source", "amplitude_s"]
    ):
        arrays = {}
        for metric in ["affected_fraction", "indirect_affected"]:
            selected = part.loc[part.metric.eq(metric)]
            if selected.duplicated(["service_date", "replication", "factor"]).any():
                raise ValueError("duplikat siatki przejścia")
            frame = selected.pivot(
                index=["service_date", "replication"], columns="factor", values="value"
            )
            if set(frame.index) != set(expected) or set(frame.columns) != set(factors):
                raise ValueError("niekompletna siatka przejścia")
            array = frame.reindex(index=expected, columns=factors).to_numpy(float)
            if not np.isfinite(array).all():
                raise ValueError("brakujące wsparcie głównej metryki")
            arrays[metric] = array.reshape(
                len(raw["days"]), raw["replications"], len(factors)
            )
        values = arrays["affected_fraction"].mean(axis=0)
        differences = np.diff(values, axis=1)
        mean = differences.mean(axis=0)
        sampled = differences[draws].mean(axis=1)
        radius = float(
            np.quantile(np.max(abs(sampled - mean), axis=1), bootstrap["confidence"])
        )
        slopes = mean / np.diff(factors)
        largest = float(slopes.min())
        fastest = [
            [a, b]
            for i, (a, b) in enumerate(pairwise(factors))
            if largest < 0 and np.isclose(slopes[i], largest, atol=1e-12, rtol=0)
        ]
        for i, (a, b) in enumerate(pairwise(factors)):
            bands.append(
                {
                    "scope": scope,
                    "source": source,
                    "amplitude_s": amplitude,
                    "from_factor": a,
                    "to_factor": b,
                    "effect": mean[i],
                    "simultaneous_low": mean[i] - radius,
                    "simultaneous_high": mean[i] + radius,
                    "slope": slopes[i],
                }
            )
        any_block = (arrays["indirect_affected"] > 0).any(axis=0)
        candidate = next(
            (factors[i] for i in range(len(factors)) if not any_block[:, i:].any()),
            np.nan,
        )
        records.append(
            {
                "scope": scope,
                "source": source,
                "amplitude_s": amplitude,
                "empirical_extinction_factor": candidate,
                "extinction_status": "observed_zero_tail"
                if np.isfinite(candidate)
                else "right_censored_gt_max_factor",
                "max_factor": max(factors),
                "fastest_intervals": json.dumps(fastest),
                "zero_block_pointwise_upper95": 1 - alpha ** (1 / raw["replications"]),
                "zero_block_simultaneous_m_upper95": 1
                - (alpha / len(factors)) ** (1 / raw["replications"]),
                "n_independent_blocks": raw["replications"],
            }
        )
    return pd.DataFrame(records), pd.DataFrame(bands)


def report_full(output: Path):
    """Weryfikuje pełne N=30, zapisuje CI, granice empiryczne i raport HTML.

    Args:
        output: Katalog zakończonego C4 z kompletnymi niezmiennymi partycjami.

    Returns:
        Ścieżka raportu HTML. checks.json potwierdza pełne N, nie samą bramkę C3.

    Raises:
        ValueError: Brak/uszkodzenie komórki, wymuszeń albo niezgodna rewizja.
        AssertionError: Naruszone kontrole chronologii, dawki lub zerowych kontrastów.
    """
    identity = json.loads((output / "run.json").read_text())["identity"]
    if identity["revision"] != "C4-full-fixed-grid-v1":
        raise ValueError("nieobsługiwana rewizja raportu")
    raw = identity["protocol"]
    if raw.get("replications") != 30:
        raise ValueError("raport wymaga pełnego N=30")
    if not completed_partition(output, "inputs"):
        raise ValueError("brak wejść C4")
    frames, diagnostics, provenance, oracles, times, exposures = [], [], [], [], [], []
    for day in raw["days"]:
        for rep in range(raw["replications"]):
            if not completed_partition(output, f"forcing-{day}-{rep:04d}"):
                raise ValueError("niekompletne wymuszenia C4")
            for scope in raw["scopes"]:
                for source in raw["sources"]:
                    key = f"{scope}-{source['anchor_route']}-{day}-{rep:04d}"
                    if not completed_partition(output, key):
                        raise ValueError("niekompletne N=30 C4")
                    part = output / "partitions" / key
                    frames.append(pd.read_parquet(part / "metrics.parquet"))
                    diagnostics.append(pd.read_parquet(part / "chronology.parquet"))
                    provenance.append(pd.read_parquet(part / "provenance.parquet"))
                    times.append(pd.read_parquet(part / "timing.parquet"))
                    exposures.append(pd.read_parquet(part / "exposure.parquet"))
                    if rep < 3:
                        oracles.append(pd.read_parquet(part / "oracle.parquet"))
    metrics = pd.concat(frames, ignore_index=True)
    diag = pd.concat(diagnostics, ignore_index=True)
    prov = pd.concat(provenance, ignore_index=True)
    oracle = pd.concat(oracles, ignore_index=True)
    timing = pd.concat(times, ignore_index=True)
    exposure = pd.concat(exposures, ignore_index=True)
    cell = ["scope", "source", "service_date", "replication", "factor", "amplitude_s"]
    expected = (
        len(raw["scopes"])
        * len(raw["sources"])
        * len(raw["days"])
        * raw["replications"]
        * len(raw["layover_factors"])
        * len(raw["shock_delays_s"])
    )
    assert len(diag) == expected and not diag.duplicated(cell).any()
    assert (
        diag.negative_travel_count.eq(0).all()
        and diag.overlapping_trips.eq(0).all()
        and diag.minimum_turnaround_violations.eq(0).all()
    )
    assert (
        diag.minimum_actual_travel_s.ge(1 - 1e-6).all()
        and diag.outside_graph_max_abs_s.le(1e-6).all()
    )
    assert (
        metrics.query(
            "amplitude_s==0 and metric in ['affected_courses','mean_extra_s','max_extra_s']"
        )
        .value.abs()
        .le(1e-6)
        .all()
    )
    assert metrics.query("metric=='other_affected'").value.eq(0).all()
    assert metrics.groupby(["scope", "service_date"]).n.nunique().eq(1).all()
    for _, g in diag.groupby(
        ["scope", "source", "service_date", "replication", "amplitude_s"]
    ):
        assert (
            g.nominal_dose_s.nunique() == 1
            and g.effective_dose_s.max() - g.effective_dose_s.min() <= 1e-6
        )
    assert len(oracle) == 54 and oracle.max_abs_difference_s.le(1e-6).all()
    summary, adjacent = summarize_grid(metrics, raw)
    transitions, bands = transition_summary(metrics, raw)
    analysis_identity = {
        "run_sha256": sha256(output / "run.json"),
        "report_code_sha256": sha256(Path(__file__)),
    }
    analysis = "analysis-v1"
    if not completed_partition(output, analysis):
        write_partition(
            output,
            analysis,
            {
                "summary.parquet": summary,
                "adjacent.parquet": adjacent,
                "transitions.parquet": transitions,
                "simultaneous-bands.parquet": bands,
                "provenance.parquet": prov,
                "chronology.parquet": diag,
                "timing.parquet": timing,
                "exposure.parquet": exposure,
                "identity.parquet": pd.DataFrame([analysis_identity]),
            },
        )
    else:
        saved = (
            pd.read_parquet(output / "partitions" / analysis / "identity.parquet")
            .iloc[0]
            .to_dict()
        )
        if saved != analysis_identity:
            raise ValueError("zmieniony kod analizy; nowa wersja analizy wymagana")
    for name, table in [
        ("summary", summary),
        ("adjacent", adjacent),
        ("transitions", transitions),
        ("simultaneous-bands", bands),
    ]:
        table.to_csv(output / f"{name}.csv", index=False)
    (output / "reports").mkdir(exist_ok=True)
    main = summary.loc[
        summary.threshold_s.eq(raw["affected_threshold_s"])
        & summary.metric.eq("affected_fraction")
        & summary.amplitude_s.gt(0)
    ]
    for scope, g in main.groupby("scope"):
        fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), layout="constrained")
        for ax, source in zip(axes, ["194", "494", "179"]):
            for amp, rows in g.loc[g.source.astype(str).eq(source)].groupby(
                "amplitude_s"
            ):
                rows = rows.sort_values("factor")
                line = ax.plot(
                    rows.factor, 100 * rows.value, marker="o", label=f"A={amp:g} s"
                )[0]
                ax.fill_between(
                    rows.factor,
                    100 * rows.ci_low,
                    100 * rows.ci_high,
                    color=line.get_color(),
                    alpha=0.12,
                )
            ax.set(
                title=f"Odcinek kotwicy {source}",
                xlabel="Mnożnik rezerwy",
                ylabel="Dotknięte kursy [% kohorty]",
            )
            ax.grid(alpha=0.25)
            ax.legend(fontsize=8)
            ax.axvline(1, color="gray", ls="--", lw=1)
        fig.suptitle(
            f"C4 - {scope}, próg przyrostu 30 s\nN=30/dzień, dni równo; punktowe 95% CI Monte Carlo"
        )
        fig.savefig(output / "reports" / f"{scope}-curves.png", dpi=150)
        plt.close(fig)
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.8), layout="constrained")
    vmax = float(main.value.max() * 100)
    for i, scope in enumerate(raw["scopes"]):
        for j, source in enumerate(["194", "494", "179"]):
            table = (
                main.loc[main.scope.eq(scope) & main.source.astype(str).eq(source)]
                .pivot(index="amplitude_s", columns="factor", values="value")
                .sort_index()
            )
            im = axes[i, j].imshow(
                table.to_numpy() * 100, origin="lower", aspect="auto", vmin=0, vmax=vmax
            )
            axes[i, j].set(
                title=f"{scope} / {source}",
                xlabel="Mnożnik rezerwy",
                ylabel="A [s]",
                xticks=range(len(table.columns)),
                xticklabels=[f"{v:g}" for v in table.columns],
                yticks=range(len(table.index)),
                yticklabels=[f"{v:g}" for v in table.index],
            )
    fig.colorbar(
        im, ax=axes.ravel().tolist(), label="Dotknięte kursy [% oryginalnej kohorty]"
    )
    fig.suptitle("C4: stałe źródła i tło, warunkowy zasięg przyrostu >=30 s")
    fig.savefig(output / "reports/heatmaps.png", dpi=150)
    plt.close(fig)
    checks = {
        "full_n_complete": True,
        "replications_per_day": 30,
        "days": len(raw["days"]),
        "paired_units": len(times),
        "logical_realizations": expected,
        "negative_travel": 0,
        "overlaps": 0,
        "minimum_turnaround_violations": 0,
        "constant_dose": True,
        "frozen_cohort": True,
        "c3_matched_units": len(oracle),
        "c3_metric_rows": int(oracle.metric_rows.sum()),
        "c3_max_abs_difference_s": float(oracle.max_abs_difference_s.max()),
        "run_sha256": sha256(output / "run.json"),
        "analysis_identity": analysis_identity,
    }
    (output / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    html = """<!doctype html><html lang="pl"><meta charset="utf-8"><title>M5 #33 C4</title><style>body{font:16px system-ui;max-width:1300px;margin:30px auto;padding:0 20px}img{max-width:100%}table{border-collapse:collapse;font-size:13px}td,th{padding:5px;border:1px solid #ccc}pre{white-space:pre-wrap}</style><h1>M5 #33 - pełny C4</h1><p>Stałe źródła i przyrosty, rzeczywisty plan C2. N=30/dzień, 3 dni. Wnioski warunkowe na modelu i znanych dniach; CI nie obejmuje niepewności parametrów. Zmiana oferty i koszt obiegów pozostają istotne.</p><p>Przedział największego spadku to opis siatki. Granica empirycznego wygaszenia oznacza brak pośrednich kursów >=30 s we wszystkich próbach i większych m. Nie dowodzi zerowego ryzyka. Większa siatka lub inne źródła wymagają nowego protokołu.</p>"""
    for scope in raw["scopes"]:
        html += f'<img src="{escape(scope)}-curves.png" alt="Krzywe zasięgu {escape(scope)}">'
    html += (
        '<img src="heatmaps.png" alt="Mapy zasięgu m i A"><h2>Granice empiryczne i opis zmiany</h2>'
        + transitions.to_html(index=False)
        + "<h2>Kontrole kompletności</h2><pre>"
        + escape(json.dumps(checks, indent=2))
        + "</pre></html>"
    )
    (output / "reports/index.html").write_text(html)
    return output / "reports/index.html"


def main():
    """Tworzy raport wyłącznie dla kompletnego, zweryfikowanego pełnego C4."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report_full(args.output)


if __name__ == "__main__":
    main()
