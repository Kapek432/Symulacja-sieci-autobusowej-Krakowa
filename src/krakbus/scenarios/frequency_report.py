"""Zasoby rozkładowe i przedziały pracy pojazdów w raportach częstotliwości."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import verify_snapshot
from krakbus.scenarios.protocol import ScenarioProtocol
from krakbus.scenarios.runner import read_variant_plan


def render_frequency_figures(
    run: Path, protocol: ScenarioProtocol, analysis: Path
) -> dict[str, Path]:
    """Zapisuje tabelę zasobów i wykresy odstępów oraz obiegów S3.

    Args:
        run: Katalog przebiegu ze zweryfikowanymi planami i tabelami resources.
        protocol: Protokół zawierający co najmniej jeden wariant częstotliwości.
        analysis: Katalog analizy, którego nazwa wyznacza katalog raportu.

    Returns:
        Słownik resources, headways i blocks ze ścieżkami CSV oraz dwóch plików PNG.
        Statystyki odstępów [s] są uśredniane po dniach, obiegi pokazują pierwszy dzień.

    Raises:
        ValueError: Brakuje audytu zasobów lub planu wariantu w snapshocie wejść.
    """
    record = verify_snapshot(run / "partitions/inputs")
    frames = []
    for day in protocol.days:
        for variant in protocol.variants:
            name = f"resources/{day}/{variant.name}.parquet"
            if name not in record["files"]:
                raise ValueError("brak audytu zasobów wariantu")
            frames.append(
                pd.read_parquet(run / "partitions/inputs" / name).assign(
                    service_date=day, variant=variant.name
                )
            )
    resources = pd.concat(frames, ignore_index=True)
    baseline = resources.loc[
        resources.variant.eq("baseline"), ["service_date", "scope", "trips"]
    ].rename(columns={"trips": "baseline_trips"})
    resources = resources.merge(
        baseline, on=["service_date", "scope"], validate="many_to_one"
    )
    resources["trip_change_pct"] = 100 * (
        resources.trips / resources.baseline_trips - 1
    )
    output = run / "reports" / analysis.name
    output.mkdir(parents=True, exist_ok=True)
    resources.to_csv(output / "resources.csv", index=False)
    routes = next(v.frequency.routes for v in protocol.variants if v.frequency)
    part = resources.loc[resources.scope.isin(routes)]
    means = part.groupby(["variant", "scope"])[
        ["headway_median_s", "headway_p90_s"]
    ].mean()
    fig, ax = plt.subplots(figsize=(10, 4), constrained_layout=True)
    means.plot.bar(ax=ax)
    ax.set(
        ylabel="Odstęp rozkładowy [s]",
        title="Średnie statystyk po dniach; rzeczywiste liczby kursów w tabeli",
    )
    fig.savefig(output / "frequency-headways.png", dpi=130)
    plt.close(fig)
    fig, axes = plt.subplots(
        len(protocol.variants),
        1,
        figsize=(12, 10),
        constrained_layout=True,
        squeeze=False,
    )
    for ax, variant in zip(axes.flat, protocol.variants):
        plan = read_variant_plan(run, protocol.days[0], variant.name)
        plan = plan.loc[plan.route_id.astype(str).isin(routes)]
        spans = (
            plan.groupby(["block_key", "trip_id"])
            .agg(start=("dep_s", "min"), end=("arr_s", "max"))
            .reset_index()
        )
        blocks = {b: i for i, b in enumerate(sorted(spans.block_key.unique()))}
        for row in spans.itertuples():
            ax.plot(
                [row.start / 3600, row.end / 3600], [blocks[row.block_key]] * 2, lw=3
            )
        ax.set(
            title=f"{protocol.days[0]} {variant.name}",
            xlabel="Godzina usługi GTFS",
            ylabel="Blok",
        )
        ax.set_yticks(np.arange(len(blocks)))
    fig.savefig(output / "frequency-blocks.png", dpi=130)
    plt.close(fig)
    return {
        "resources": output / "resources.csv",
        "headways": output / "frequency-headways.png",
        "blocks": output / "frequency-blocks.png",
    }
