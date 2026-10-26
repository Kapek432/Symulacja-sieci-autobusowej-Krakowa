"""Przygotowanie niezmiennej analizy interakcji wyłącznie z migawki calib."""

import argparse
import logging
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.interactions import interaction_analysis
from krakbus.calib.snapshot import (
    create_snapshot,
    load_network,
    sha256,
    verify_snapshot,
)
from krakbus.calib.summary import KEY, normalize
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging

logger = logging.getLogger("assess_interactions")


def prepare_inputs(snapshot: Path, routes: list[str]):
    """Odtwarza zdarzenia i rozkład z zamrożonej migawki calib.

    GTFS i surowe zdarzenia z utrwalonej migawki, bez bieżącego data/events. Pierwszy
    dobry przyjazd i ostatni dobry odjazd są wybierane niezależnie, tak jak w S.
    Znaczniki czasu odtwarzamy z opóźnienia i rozkładu tej migawki.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        routes: Identyfikatory wybranych linii.

    Returns:
        Kanoniczne obserwacje, plan GTFS i diagnostyka pokrycia.

    Raises:
        ValueError: Analiza interakcji wymaga calib; linie poza zakresem migawki; brak
            dni calib; niezgodny dzień surowych zdarzeń; obserwacja nie pasuje do kluczy
            GTFS migawki.
    """
    meta = verify_snapshot(snapshot)["metadata"]
    if meta.get("partition", "calib") != "calib":
        raise ValueError("analiza interakcji wymaga calib")
    if not routes or set(routes) - set(meta["routes"]):
        raise ValueError("linie poza zakresem migawki")
    days = meta["split"]["calib"]
    if not days:
        raise ValueError("brak dni calib")
    canonical, plans, ambiguous = [], [], 0
    for day in days:
        net = load_network(snapshot, day)
        selected = net.trips.loc[net.trips.route_id.astype(str).isin(routes)]
        plan = (
            net.stop_times.loc[net.stop_times.trip_id.isin(selected.index)]
            .merge(
                selected[["route_id", "direction_id"]],
                left_on="trip_id",
                right_index=True,
                validate="many_to_one",
            )
            .assign(service_date=day)
            .sort_values(KEY)
        )
        group = plan.groupby(["service_date", "trip_id"])
        position = group.cumcount()
        plan["is_first"] = position.eq(0)
        plan["is_last"] = position.eq(group.trip_id.transform("size") - 1)
        plans.append(plan)
        raw = pd.read_parquet(snapshot / "raw/events" / f"{day}.parquet")
        if raw.empty or set(raw.service_date.astype(str)) != {day}:
            raise ValueError("niezgodny dzień surowych zdarzeń")
        raw = raw.loc[raw.trip_id.astype(str).isin(selected.index.astype(str))]
        obs, bad = normalize(raw, "obs")
        ambiguous += bad
        joined = obs.merge(
            plan, on=KEY, how="left", validate="one_to_one", indicator=True
        )
        if joined._merge.ne("both").any():
            raise ValueError("obserwacja nie pasuje do kluczy GTFS migawki")
        joined = joined.drop(columns="_merge")
        joined["arr_ts"] = net.day_start + joined.arr_s + joined.arr_delay_s
        joined["dep_ts"] = net.day_start + joined.dep_s + joined.dep_delay_s
        canonical.append(joined)
    observed = (
        pd.concat(canonical, ignore_index=True).sort_values(KEY).reset_index(drop=True)
    )
    plan = pd.concat(plans, ignore_index=True).sort_values(KEY).reset_index(drop=True)
    coverage = {
        "days": sorted(days),
        "ambiguous_trips": ambiguous,
        "planned_rows": len(plan),
        "observed_rows": len(observed),
        "missing_arrivals": int(
            (~np.isfinite(observed.arr_ts.to_numpy(dtype=float, na_value=np.nan))).sum()
        ),
        "missing_departures": int(
            (~np.isfinite(observed.dep_ts.to_numpy(dtype=float, na_value=np.nan))).sum()
        ),
    }
    return observed, plan, coverage


def _render(regressions, directory):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13, 5), layout="constrained")
    for ax, name, title, unit in zip(
        axes,
        ["headway_error_change", "dwell_headway", "blocking_gap_contrast"],
        ["Zmiana błędu odstępu", "Postój a odstęp", "Krótki odstęp vs kontrola"],
        ["β [bezwymiarowe]", "β [s/s]", "Różnica postoju [s]"],
    ):
        group = regressions.loc[regressions.analysis.eq(name)].reset_index(drop=True)
        labels = []
        for i, row in group.iterrows():
            labels.append(f"{row.scope}/{row.regime} (n={row.n})")
            if pd.notna(row.beta):
                ax.plot(row.beta, i, "o", color="tab:blue")
            else:
                ax.text(
                    0.02, i, row.status, transform=ax.get_yaxis_transform(), fontsize=7
                )
            if pd.notna(row.ci_low) and pd.notna(row.ci_high):
                ax.hlines(i, row.ci_low, row.ci_high, color="tab:blue")
        ax.axvline(0, color="0.5", linestyle=":", linewidth=0.8)
        ax.set(
            yticks=list(range(len(labels))),
            yticklabels=labels,
            xlabel=unit,
            title=title,
        )
        ax.tick_params(axis="y", labelsize=7)
    fig.suptitle(
        "Analiza obserwacyjna na calib: FE dzień × linia × kierunek × słupek × okno\nPrzedziały: 95% percentile bootstrap całych dni; mało dni, bez interpretacji przyczynowej",
        fontsize=10,
    )
    sources = {}
    for ext in ["png", "pdf"]:
        path = directory / f"interactions.{ext}"
        fig.savefig(path, dpi=170)
        sources[path.name] = path
    plt.close(fig)
    return sources


def report(snapshot: Path, directory: Path, config_path: Path, routes: list[str]):
    """Utrwala analizę odstępów, postoju i propagacji błędu na treningu.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        directory: Katalog artefaktów eksperymentu.
        config_path: Ścieżka pliku konfiguracji eksperymentu.
        routes: Identyfikatory wybranych linii.

    Returns:
        Ścieżka raportu interakcji z kopiami danych wejściowych.

    Raises:
        ValueError: Raport jest niezmienny; użyj --verify lub nowego katalogu; analiza
            nie może używać linii walidacyjnych.
    """
    if (directory / "report").exists():
        raise ValueError("raport jest niezmienny; użyj --verify lub nowego katalogu")
    raw = yaml.safe_load(config_path.read_text())
    settings = raw["calibration"]["interactions"]
    if set(routes) & set(map(str, settings["excluded_routes"])):
        raise ValueError("analiza nie może używać linii walidacyjnych")
    sources = {
        "config.yaml": config_path,
        "training-snapshot.json": snapshot / "snapshot.json",
        "interaction_report.py": Path(__file__),
        "interactions.py": Path(__file__).with_name("interactions.py"),
    }
    expected = {name: sha256(path) for name, path in sources.items()}
    observed, plan, coverage = prepare_inputs(snapshot, routes)
    analysis = interaction_analysis(observed, plan, settings, routes)
    meta = {
        "partition": "calib",
        "freeze_performed": False,
        "settings": settings,
        "coverage": coverage | analysis["coverage"],
        "training_snapshot_sha256": expected["training-snapshot.json"],
        "warning": "Observational associations within the declared route cohort, not all city traffic or causal gamma estimates. Few day clusters; percentile intervals are exploratory.",
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src").rglob("*.py"))
        },
    }
    with tempfile.TemporaryDirectory(prefix="krakbus-interactions-") as tmp:
        figures = _render(analysis["regressions"], Path(tmp))
        path = create_snapshot(
            directory,
            "report",
            meta,
            {
                "canonical.parquet": observed,
                "plan.parquet": plan,
                "regressions.parquet": analysis["regressions"],
                "headways.parquet": analysis["headways"],
                "segments.parquet": analysis["segments"],
            },
            sources | figures,
            expected_sources=expected,
        )
    logger.info(
        "Analiza interakcji: %s\n%s",
        path,
        analysis["regressions"].to_string(index=False),
    )
    return path


def main(argv=None):
    """Uruchamia interfejs CLI: Przygotowanie niezmiennej analizy interakcji wyłącznie z migawki calib.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--routes", nargs="+")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    if args.verify:
        logger.info(
            "SHA poprawne: %s",
            verify_snapshot(args.output / "report")["metadata"]["coverage"],
        )
        return
    if args.snapshot is None or not args.routes:
        parser.error("wymagane --snapshot i --routes")
    report(args.snapshot, args.output, args.config, args.routes)


if __name__ == "__main__":
    main()
