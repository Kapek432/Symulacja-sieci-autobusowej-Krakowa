"""Raport rozkładów kaskad z jawną strukturą losowań i skończoną historią."""

import argparse
import json
from html import escape
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.scenarios.cascade_stats import summarize_cascades
from krakbus.validation.artifacts import completed_partition, write_partition


def _plot_cascades(results, settings, mode, report_dir):
    fig, axes = plt.subplots(2, 2, figsize=(12, 9), layout="constrained")
    for i, scope in enumerate(settings["source_seeds"]):
        ccdf = results["ccdf"]
        curves = ccdf.loc[
            ccdf.scope.eq(scope) & ccdf.threshold_s.eq(settings["primary_threshold_s"])
        ]
        for m, rows in curves.groupby("factor"):
            positive = rows.probability.gt(0)
            for ax in axes[i]:
                color = ax.plot(
                    rows.loc[positive, "size"],
                    rows.loc[positive, "probability"],
                    marker=".",
                    label=f"m={m:g}",
                )[0].get_color()
                reference = rows.geometric_capacity_reference.gt(0)
                if reference.any():
                    ax.plot(
                        rows.loc[reference, "size"],
                        rows.loc[reference, "geometric_capacity_reference"],
                        color=color,
                        ls="--",
                        label=f"geometryczny/H, m={m:g}",
                    )
                ax.set_yscale("log")
                ax.grid(alpha=0.2)
                ax.legend(fontsize=8)
                ax.set(xlabel="S - liczba dotkniętych kursów", ylabel="P(S >= s)")
        axes[i, 0].set_xscale("log")
        axes[i, 0].set_title(f"{scope}: log-log")
        axes[i, 1].set_title(f"{scope}: semi-log")
    ci_note = (
        "skrzyżowany bootstrap źródeł/tła"
        if mode == "full"
        else "diagnostyka, brak naukowych CI"
    )
    fig.suptitle(
        f"Kaskady opóźnień: pojedynczy odcinek kursu, A={settings['amplitude_s']:g} s, próg {settings['primary_threshold_s']} s\n{mode}, N={settings['replications_used']}/dzień, {settings['sources_used']} źródeł/panel/dzień; {ci_note}"
    )
    fig.savefig(report_dir / "cascade-ccdf.png", dpi=150)
    plt.close(fig)


def report_cascades(output: Path):
    """Sprawdza pełny etap #34 i zapisuje rozkłady, niepewność oraz ogon.

    Args:
        output: Katalog odrębnego smoke albo pełnego eksperymentu #34.

    Returns:
        Ścieżka HTML. Smoke ma jawnie brak naukowych CI. checks.json jest bramką
        full, a verification pełnego przebiegu wymaga dodatkowo kontroli wznowienia.

    Raises:
        ValueError: Nieobsługiwana rewizja, audit zamiast symulacji lub brak partycji.
        AssertionError: Niekompletne pary, niespójne kaskady albo naruszenia kontroli.
    """
    identity = json.loads((output / "run.json").read_text())["identity"]
    if identity["revision"] != "M5-34-single-source-v1" or identity["mode"] == "audit":
        raise ValueError("audit nie jest raportem eksperymentu kaskad")
    mode = identity["mode"]
    settings = identity["settings"]
    days = identity["days"]
    for key in ["inputs", "panels"]:
        if not completed_partition(output, key):
            raise ValueError("brak wejść lub paneli kaskad")
    frames, audits, timing, oracle = [], [], [], []
    for day in days:
        for rep in range(settings["replications_used"]):
            if not completed_partition(output, f"forcing-{day}-{rep:04d}"):
                raise ValueError("brak wymuszeń kaskad")
            for scope in settings["source_seeds"]:
                key = f"{scope}-{day}-{rep:04d}"
                part = output / "partitions" / key
                if not completed_partition(output, key):
                    raise ValueError("niekompletne kaskady")
                frames.append(pd.read_parquet(part / "samples.parquet"))
                audits.append(pd.read_parquet(part / "baseline-audit.parquet"))
                timing.append(pd.read_parquet(part / "timing.parquet"))
                if mode == "smoke":
                    oracle.append(pd.read_parquet(part / "oracle.parquet"))
    samples = pd.concat(frames, ignore_index=True)
    audit = pd.concat(audits, ignore_index=True)
    times = pd.concat(timing, ignore_index=True)
    expected = (
        len(settings["source_seeds"])
        * len(days)
        * settings["sources_used"]
        * settings["replications_used"]
        * len(settings["factors"])
        * len(settings["thresholds_s"])
    )
    assert len(samples) == expected
    assert not samples.duplicated(
        [
            "scope",
            "service_date",
            "replication",
            "source_index",
            "factor",
            "threshold_s",
        ]
    ).any()
    assert (
        np.isfinite(samples[["size", "lines", "capacity", "effective_dose_s"]])
        .all()
        .all()
    )
    assert samples["size"].ge(0).all() and samples["size"].le(samples.capacity).all()
    assert samples.lines.ge(0).all() and samples.lines.le(samples["size"]).all()
    assert (samples.local_affected + samples.group_affected).eq(samples["size"]).all()
    assert (
        samples.loc[samples.boundary_limited, "size"]
        .eq(samples.loc[samples.boundary_limited, "capacity"])
        .all()
    )
    assert samples.effective_dose_s.between(0, settings["amplitude_s"] + 1e-6).all()
    assert samples.nominal_dose_s.eq(settings["amplitude_s"]).all()
    assert (
        samples.groupby(["scope", "service_date", "replication", "source_index"])
        .effective_dose_s.nunique()
        .eq(1)
        .all()
    )
    assert (
        samples.groupby(["scope", "service_date", "source_index"])
        .capacity.nunique()
        .eq(1)
        .all()
    )
    assert (
        audit.negative_travel_count.eq(0).all()
        and audit.overlapping_trips.eq(0).all()
        and audit.minimum_turnaround_violations.eq(0).all()
    )
    assert (
        audit.minimum_actual_travel_s.ge(1 - 1e-6).all()
        and times.zero_control_passed.all()
    )
    oracle_max = np.nan
    if mode == "smoke":
        checked = pd.concat(oracle, ignore_index=True)
        assert len(checked) == len(days) * len(settings["source_seeds"]) * 2
        oracle_max = float(checked.max_abs_difference_s.max())
        assert oracle_max <= 1e-6
    results = summarize_cascades(samples, settings, days)
    analysis_id = {
        "run_sha256": sha256(output / "run.json"),
        "report_code_sha256": sha256(Path(__file__)),
    }
    if not completed_partition(output, "analysis-v1"):
        write_partition(
            output,
            "analysis-v1",
            {
                **{f"{name}.parquet": frame for name, frame in results.items()},
                "samples.parquet": samples,
                "baseline-audit.parquet": audit,
                "timing.parquet": times,
                "identity.parquet": pd.DataFrame([analysis_id]),
            },
        )
    elif (
        pd.read_parquet(output / "partitions/analysis-v1/identity.parquet")
        .iloc[0]
        .to_dict()
        != analysis_id
    ):
        raise ValueError("inna tożsamość analizy kaskad")
    for name, frame in results.items():
        frame.to_csv(output / f"{name}.csv", index=False)
    report_dir = output / "reports"
    report_dir.mkdir(exist_ok=True)
    _plot_cascades(results, settings, mode, report_dir)
    main = results["summary"].loc[
        lambda f: (
            f.threshold_s.eq(settings["primary_threshold_s"])
            & f.metric.isin(
                [
                    "mean_size",
                    "p_ge2",
                    "p_ge10",
                    "mean_lines",
                    "p_boundary_limited",
                    "p_zero",
                ]
            )
        )
    ]
    tail = results["tails"].loc[
        lambda f: f.threshold_s.eq(settings["primary_threshold_s"])
    ]
    checks = {
        "mode": mode,
        "smoke_passed": mode == "smoke",
        "full_n_complete": mode == "full" and settings["replications_used"] == 30,
        "sources_per_panel_day": settings["sources_used"],
        "replications_per_day": settings["replications_used"],
        "days": len(days),
        "paired_shocks": expected // len(settings["thresholds_s"]),
        "logical_realizations": 2 * expected // len(settings["thresholds_s"]),
        "sample_rows": expected,
        "baseline_negative_travel": 0,
        "baseline_overlaps": 0,
        "minimum_turnaround_violations": 0,
        "zero_controls": True,
        "path_invariants_passed": True,
        "constant_dose": True,
        "oracle_max_difference_s": oracle_max if np.isfinite(oracle_max) else None,
        "run_sha256": sha256(output / "run.json"),
        "analysis_identity": analysis_id,
    }
    (output / "checks.json").write_text(
        json.dumps(checks, indent=2, allow_nan=False) + "\n"
    )
    html = """<!doctype html><html lang="pl"><meta charset="utf-8"><title>M5 #34 - kaskady</title><style>body{font:16px system-ui;max-width:1400px;margin:30px auto;padding:0 20px}img{max-width:100%}table{border-collapse:collapse;font-size:13px}td,th{padding:5px;border:1px solid #ccc}pre{white-space:pre-wrap}</style><h1>M5 #34 - rozkład wielkości kaskad</h1><p>Stałe pojedyncze źródła i tło C4, rzeczywiste plany C2, gamma=0. Panele city i network27 mają inne populacje źródeł. CI warunkowe na modelu i dniach; powtarzane źródła i losowania tła nie są niezależnymi wierszami.</p><p>S obejmuje dostępną historię łańcucha. Boundary_limited oznacza efekt na końcu danych, nie potwierdzone wygaszenie. Przerywana krzywa geometryczna to opisowy odpowiednik wykładniczego z pojemnością H. Heterogeniczność i granice obiegów mogą zmieniać ogon; prosta na log-log ani odchylenie od wykładniczego nie dowodzą prawa potęgowego. Zera pozostają w metrykach, a logarytm rysujemy tylko dla dodatniej CCDF.</p>"""
    html += (
        '<img src="cascade-ccdf.png" alt="CCDF kaskad log-log i semi-log"><h2>Miary główne</h2>'
        + main.to_html(index=False)
        + "<h2>Opisowy ogon od S=5</h2>"
        + tail.to_html(index=False)
        + "<h2>Kontrole</h2><pre>"
        + escape(json.dumps(checks, indent=2))
        + "</pre></html>"
    )
    (report_dir / "index.html").write_text(html)
    return report_dir / "index.html"


def main():
    """Tworzy raport dla zakończonego smoke albo pełnych kaskad #34."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report_cascades(args.output)


if __name__ == "__main__":
    main()
