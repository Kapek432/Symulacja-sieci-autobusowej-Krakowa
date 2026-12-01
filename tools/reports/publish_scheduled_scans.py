"""Publikuje sprawdzone wyniki ponowionych skanów rezerwy, kaskad i gamma."""

import json
import shutil

import matplotlib.pyplot as plt
import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.threshold_inputs import load_design, prepare_inputs


def _plot_bunching(summary, target):
    fig, axes = plt.subplots(2, 3, figsize=(14, 7), layout="constrained")
    labels = {"route": "Ta sama linia", "stop": "Wspólny przystanek"}
    for i, (panel, title) in enumerate(
        [("corridor", "Korytarz sześciu linii"), ("dense", "Linia 179")]
    ):
        for j, (metric, ylabel, scale) in enumerate(
            [
                ("cv_h", "CV odstępu", 1),
                ("close_fraction", "Bliskie pary [%]", 100),
                ("rejected", "Przebiegi poza domeną [%]", 100),
            ]
        ):
            ax = axes[i, j]
            rows = summary.loc[summary.panel.eq(panel) & summary.metric.eq(metric)]
            for scope, group in rows.groupby("scope"):
                group = group.loc[group.value.notna()].sort_values("gamma")
                ax.plot(group.gamma, scale * group.value, "o-", label=labels[scope])
                ax.fill_between(
                    group.gamma, scale * group.ci_low, scale * group.ci_high, alpha=0.15
                )
            if metric != "rejected":
                upper = float(rows.loc[rows.value.notna(), "gamma"].max())
                ax.set_xlim(-max(upper * 0.05, 0.00005), max(upper * 1.05, 0.001))
            ax.set(title=title, xlabel="Siła sprzężenia gamma", ylabel=ylabel)
            ax.grid(alpha=0.2)
            ax.legend(fontsize=8)
    fig.suptitle(
        "Sprzężenie autobusów po ponownym dopasowaniu DES\n30 powtórzeń na dobę, trzy doby; pasma 95% dla sparowanych powtórzeń"
    )
    fig.savefig(target / "bunching-gamma.png", dpi=160)
    plt.close(fig)


def _plot_cascades(frame, target):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    for i, (scope, title) in enumerate(
        [("city_active_per_day", "Cała sieć"), ("network27", "Panel 27 linii")]
    ):
        for j in range(2):
            ax = axes[i, j]
            for factor, group in frame.loc[
                frame.scope.eq(scope) & frame.threshold_s.eq(30)
            ].groupby("factor"):
                group = group.loc[group.probability.gt(0)].sort_values("size")
                line = ax.plot(
                    group["size"],
                    group.probability,
                    "o-",
                    ms=3,
                    label=f"Zapas x{factor:g}",
                )[0]
                reference = group.loc[group.geometric_capacity_reference.gt(0)]
                if len(reference):
                    ax.plot(
                        reference["size"],
                        reference.geometric_capacity_reference,
                        "--",
                        color=line.get_color(),
                        label=f"Odniesienie geometryczne, x{factor:g}",
                    )
            ax.set_yscale("log")
            if j == 0:
                ax.set_xscale("log")
            ax.set(
                title=title
                + (
                    " - skale logarytmiczne"
                    if j == 0
                    else " - logarytmiczna oś pionowa"
                ),
                xlabel="s - liczba dotkniętych kursów",
                ylabel="P(S >= s)",
            )
            ax.grid(alpha=0.2)
            ax.legend(fontsize=8)
    fig.suptitle(
        "Kaskady po dodaniu 5 min na jednym odcinku; próg dodatkowego opóźnienia 30 s\n100 źródeł na panel i dobę, po 30 powtórzeń w trzech dobach"
    )
    fig.savefig(target / "cascade-ccdf.png", dpi=150)
    plt.close(fig)


def main():
    """Sprawdza kompletność, zapisuje agregaty, koszty i manifest prezentacji."""
    root = ROOT / "data/processed/scheduled-start-refit-v1"
    dest = ROOT / "docs/benchmarks"
    figdir = ROOT / "docs/figures/scenario-experiments/scheduled-start-v2"
    figdir.mkdir(parents=True, exist_ok=True)
    result = {}
    sources = {}
    specs = {
        "reserve": ("reserve-scan-v1", ["summary", "adjacent", "transitions"]),
        "cascade": ("cascade-full-v1", ["summary", "paired", "tails"]),
        "bunching": ("bunching-full-v1", ["summary", "paired", "coverage"]),
    }
    for name, (folder, names) in specs.items():
        run = root / folder
        checks = json.loads((run / "checks.json").read_text())
        if not checks.get("full_n_complete") or checks["run_sha256"] != sha256(
            run / "run.json"
        ):
            raise ValueError("Nieukończony skan " + name)
        identity = json.loads((run / "run.json").read_text())["identity"]
        part = run / "partitions/analysis-v1"
        verify_snapshot(part)
        for p in [run / "run.json", run / "checks.json", part / "snapshot.json"]:
            sources[str(p.relative_to(ROOT))] = sha256(p)
        tables = {}
        for table in names:
            p = run / (table + ".csv")
            frame = pd.read_csv(p, dtype={"source": str})
            sources[str(p.relative_to(ROOT))] = sha256(p)
            if name == "reserve" and table != "transitions":
                frame = frame.loc[
                    frame.threshold_s.eq(30)
                    & frame.metric.isin(
                        ["affected_fraction", "affected_courses", "indirect_affected"]
                    )
                    & frame.contrast.eq("shock")
                ]
            if name == "cascade" and table != "tails":
                frame = frame.loc[frame.threshold_s.eq(30)]
            frame.to_csv(dest / f"scheduled-refit-{name}-scan-{table}.csv", index=False)
            tables[table] = json.loads(frame.to_json(orient="records"))
        result[name] = {
            "checks": checks,
            "tables": tables,
            "days": identity.get("days", identity.get("protocol", {}).get("days")),
        }
    design = ROOT / "configs/experiments/scheduled-start-v2/reserve-scan.yaml"
    raw = load_design(design)
    inputs, cfg, _, _ = prepare_inputs(raw)
    stop_names = (
        inputs.stops.assign(stop_id=inputs.stops.stop_id.astype(str))
        .set_index("stop_id")
        .stop_name.to_dict()
    )
    source_segments = [
        dict(
            spec,
            from_name=stop_names[str(spec["from_stop"])],
            to_name=stop_names[str(spec["to_stop"])],
        )
        for spec in raw["sources"]
    ]
    costs = []
    for day in raw["days"]:
        for factor in raw["layover_factors"]:
            _, lineage, blocks = materialize_reserve(
                inputs.networks[day], cfg.model, factor
            )
            costs.append(
                {
                    "service_date": day,
                    "factor": factor,
                    "block_count": len(blocks),
                    "additional_block_hours_vs_original": float(
                        blocks.span_change_s.sum() / 3600
                    ),
                    "shifted_courses": int(lineage.shift_s.abs().gt(1e-6).sum()),
                    "maximum_shift_s": float(lineage.shift_s.max()),
                }
            )
    pd.DataFrame(costs).to_csv(
        dest / "scheduled-refit-reserve-scan-cost.csv", index=False
    )
    result["reserve"]["cost"] = costs
    # Plain labels for the new public figure; the numeric table remains immutable.
    summary = pd.read_csv(
        dest / "scheduled-refit-reserve-scan-summary.csv", dtype={"source": str}
    )
    plotted = summary.loc[
        summary.scope.eq("city_active_per_day")
        & summary.metric.eq("affected_fraction")
        & summary.amplitude_s.gt(0)
    ]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5), layout="constrained")
    for ax, source in zip(axes, ["194", "494", "179"]):
        for amplitude, rows in plotted.loc[plotted.source.eq(source)].groupby(
            "amplitude_s"
        ):
            rows = rows.sort_values("factor")
            ax.plot(
                rows.factor,
                100 * rows.value,
                marker="o",
                label=f"+{amplitude / 60:g} min",
            )
            ax.fill_between(
                rows.factor, 100 * rows.ci_low, 100 * rows.ci_high, alpha=0.15
            )
        ax.set(
            title=f"{next(s['from_name'] for s in source_segments if s['anchor_route'] == source)}\n-> {next(s['to_name'] for s in source_segments if s['anchor_route'] == source)}\n(kotwica {source})",
            xlabel="Mnożnik zapasu ponad minimum",
            ylabel="Kursy z dodatkowym opóźnieniem >=30 s [%]",
        )
        ax.grid(alpha=0.2)
        ax.axvline(1, color="gray", ls="--")
        ax.legend(fontsize=8)
    fig.suptitle(
        "Zapas między kursami i zasięg zakłócenia po ponownym dopasowaniu\n30 powtórzeń na dobę, trzy doby z równymi wagami; 95% przedziały Monte Carlo"
    )
    fig.savefig(figdir / "reserve-city.png", dpi=160)
    plt.close(fig)
    for filename in ["demo-marey.png", "demo-marey.gif"]:
        source = root / "bunching-full-v1/reports" / filename
        target = figdir / filename.replace("demo-marey", "bunching-marey")
        shutil.copyfile(source, target)
    _plot_bunching(
        pd.read_csv(dest / "scheduled-refit-bunching-scan-summary.csv"), figdir
    )
    ccdf_path = root / "cascade-full-v1/partitions/analysis-v1/ccdf.parquet"
    sources[str(ccdf_path.relative_to(ROOT))] = sha256(ccdf_path)
    _plot_cascades(pd.read_parquet(ccdf_path), figdir)
    payload = {
        "model_revision": "scheduled-start-v2",
        "registry_sha256": sha256(
            ROOT / "configs/calib/scheduled-start-v2/snapshot.json"
        ),
        "source_files": sources,
        "results": result,
        "figures": {
            p.name: sha256(p) for p in figdir.iterdir() if p.suffix in [".png", ".gif"]
        },
        "scope_network_routes": raw["network_routes"],
        "source_segments": source_segments,
        "publication_code": {
            name: sha256(ROOT / name)
            for name in [
                "tools/reports/publish_scheduled_scans.py",
                "tools/reports/write_scheduled_scans_report.py",
                "src/krakbus/scenarios/reserve_schedule.py",
                "src/krakbus/sim/model.py",
            ]
        },
        "note": "Same historical design, new fitted parameters and start rule. Frozen original 27-route scope. Equal day weights, paired Monte Carlo uncertainty; no calibration uncertainty and no physical critical-point claim.",
    }
    (dest / "scheduled-refit-remaining-scans.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    print({name: result[name]["checks"] for name in result})


if __name__ == "__main__":
    main()
