"""Publikuje agregaty i czytelne figury ukończonego eksperymentu nowej linii."""

import json
import shutil

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition

RELATIONS = {
    "10065>7426": "Miasteczko AGH -> Plac Inwalidów",
    "7426>11514": "Plac Inwalidów -> Arena",
    "11514>9916": "Arena -> Plac Inwalidów",
    "9916>10064": "Plac Inwalidów -> Miasteczko AGH",
}


def main():
    run = ROOT / "data/processed/scheduled-start-refit-v1/new-line-full-v1"
    checks = json.loads((run / "checks.json").read_text())
    if (
        not checks["complete"]
        or checks["run_sha256"] != sha256(run / "run.json")
        or not all(completed_partition(run, key) for key in checks["partitions"])
    ):
        raise ValueError("Nieukończona albo zmieniona symulacja nowej linii")
    if checks["original_trajectory_max_error_s"] != 0:
        raise ValueError("Dodatkowa oferta zmieniła oryginalne trajektorie")
    report = run / "report"
    destination = ROOT / "docs/figures/arena-service/scheduled-start-v2"
    destination.mkdir(exist_ok=True, parents=True)
    for name in ["koszt-oferty.png", "oczekiwanie-nowej-linii.png"]:
        shutil.copyfile(report / name, destination / name)
    for name, target in [
        ("absolute-offer.csv", "absolute"),
        ("paired-summary.csv", "pairs"),
        ("route-summary.csv", "routes"),
    ]:
        shutil.copyfile(
            report / name,
            ROOT / f"docs/benchmarks/scheduled-refit-new-line-{target}.csv",
        )
    absolute = pd.read_csv(report / "absolute-offer.csv")
    pairs = pd.read_csv(report / "paired-summary.csv")
    routes = pd.read_csv(report / "route-summary.csv", dtype={"route_id": str})
    selected = pairs.loc[
        pairs.model.eq("frequent")
        & pairs.headway_s.eq(900)
        & pairs.state.eq("realized")
        & pairs.metric.eq("W_s")
        & pairs.relation.isin(RELATIONS)
    ]
    fig, ax = plt.subplots(figsize=(10, 4.6), layout="constrained")
    y = np.arange(len(RELATIONS))
    for index, (offer, label, color) in enumerate(
        [
            ("new_line", "Nowa linia", "#126e8c"),
            ("strengthening", "Dodatkowe kursy 139/124", "#b36b28"),
        ]
    ):
        frame = (
            selected.loc[selected.offer.eq(offer)]
            .set_index("relation")
            .reindex(RELATIONS)
        )
        if (
            len(frame) != 4
            or frame.n_days_supported.ne(3).any()
            or frame[["delta", "ci_low", "ci_high"]].isna().any().any()
        ):
            raise ValueError("Niepełne sparowane porównanie oferty")
        gain = -frame.delta.to_numpy()
        bars = ax.barh(
            y + (index - 0.5) * 0.34,
            gain,
            0.34,
            color=color,
            label=label,
            xerr=[frame.ci_high - frame.delta, frame.delta - frame.ci_low],
            capsize=2,
        )
        ax.bar_label(bars, labels=[f"{v:.1f} s" for v in gain], padding=5, fontsize=9)
    ax.set_yticks(y, list(RELATIONS.values()))
    ax.invert_yaxis()
    ax.set_xlim(0, float((-selected.delta).max()) * 1.25)
    ax.set_xlabel("Spadek wskaźnika oczekiwania W względem obecnej oferty [s]")
    ax.set_title(
        "Odjazdy co 15 min, parametry grupy częstych linii\nŚrednie z trzech dób; przedziały opisują losowość przebiegów"
    )
    ax.legend(loc="lower right")
    ax.grid(axis="x", alpha=0.2)
    fig.savefig(destination / "wspolne-relacje.png", dpi=180)
    plt.close(fig)
    direct = absolute.loc[
        absolute.state.eq("realized")
        & absolute.offer.eq("new_line")
        & absolute.model.eq("frequent")
        & absolute.headway_s.eq(900)
        & absolute.relation.isin(["10065>11514", "11514>10064"])
    ]
    reliability = routes.loc[
        routes.route_id.eq("S6-AGH-ARENA") & routes.headway_s.eq(900)
    ]
    identity = json.loads((run / "run.json").read_text())["identity"]
    summary = {
        "run_sha256": checks["run_sha256"],
        "checks_sha256": sha256(run / "checks.json"),
        "design_sha256": identity["design_sha"],
        "code": identity["code"],
        "model_revision": "scheduled-start-v2",
        "days": identity["days"],
        "replications_per_day": identity["settings"]["replications"],
        "original_trajectory_max_error_s": checks["original_trajectory_max_error_s"],
        "direct_relations_frequent_15min": direct.to_dict("records"),
        "paired_waiting_frequent_15min": selected.to_dict("records"),
        "new_route_reliability_15min": reliability.to_dict("records"),
        "report_source_sha256": sha256(report / "sources.json"),
        "figures_sha256": {p.name: sha256(p) for p in destination.glob("*.png")},
    }
    (ROOT / "docs/benchmarks/scheduled-refit-new-line.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
