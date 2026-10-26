"""Opisowa zgodność lokalnego Morrisa między grupami seedów DES."""

import argparse
import logging
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import DEFAULT_CONFIG
from krakbus.logger import setup_logging

logger = logging.getLogger("compare_sensitivity")


def rank_metrics(first, second, top_k):
    """Porównuje rankingi przez korelację Spearmana i część wspólną top-k.

    Args:
        first: Pierwszy raport lub ranking do porównania.
        second: Drugi raport lub ranking do porównania.
        top_k: Liczba czołowych parametrów rankingu.

    Returns:
        Wiersze porównania i metryki z jawną regułą rozstrzygania remisów.

    Raises:
        ValueError: Niezgodne klucze rankingu lub top_k; niepoprawne efekty rankingu.
    """
    if (
        type(top_k) is not int
        or top_k < 1
        or first.empty
        or first.index.has_duplicates
        or second.index.has_duplicates
        or set(first.index) != set(second.index)
    ):
        raise ValueError("niezgodne klucze rankingu lub top_k")
    names = sorted(first.index)
    a, b = first.reindex(names), second.reindex(names)
    if (
        not np.isfinite([a.to_numpy(), b.to_numpy()]).all()
        or (a < 0).any()
        or (b < 0).any()
    ):
        raise ValueError("niepoprawne efekty rankingu")
    ra, rb = (
        a.rank(ascending=False, method="average"),
        b.rank(ascending=False, method="average"),
    )
    rho = (
        None
        if ra.std(ddof=0) == 0 or rb.std(ddof=0) == 0
        else float(np.corrcoef(ra, rb)[0, 1])
    )
    k = min(top_k, len(names))
    # Stable sort after lexicographic reindex makes boundary ties explicit and repeatable.
    ta, tb = (
        a.sort_values(ascending=False, kind="stable").head(k).index.tolist(),
        b.sort_values(ascending=False, kind="stable").head(k).index.tolist(),
    )
    overlap = sorted(set(ta) & set(tb))
    rows = pd.DataFrame(
        {
            "parameter": names,
            "effect_first": a.to_numpy(),
            "effect_second": b.to_numpy(),
            "rank_first": ra.to_numpy(),
            "rank_second": rb.to_numpy(),
        }
    )
    return rows, {
        "spearman": rho,
        "top_k": k,
        "top_first": ta,
        "top_second": tb,
        "top_k_overlap": len(overlap),
        "top_k_shared": overlap,
        "top_k_overlap_fraction": len(overlap) / k,
        "tie_rule": "average Spearman ranks; alphabetical boundary ties for top-k",
    }


def _load_report(path):
    metadata = verify_snapshot(path)["metadata"]
    r = metadata["report"]
    if (
        r["status"] != "screening_complete"
        or r["partition"] != "calib"
        or r["scope"] != "local"
        or r["invalid_points"]
    ):
        raise ValueError("wymagane kompletne lokalne raporty calib")
    tables = {
        name: pd.read_parquet(path / name)
        for name in [
            "design.parquet",
            "physical.parquet",
            "inputs/objective.parquet",
            "indices.parquet",
        ]
    }
    design = tables["design.parquet"]
    features = tables["inputs/objective.parquet"].set_index("feature")
    expected_outputs = (
        ["distance"]
        + [f"family/{f}" for f in sorted(features.family.unique())]
        + [f"feature/{f}" for f in features.index]
    )
    indices = tables["indices.parquet"].set_index(["parameter", "output"])
    expected = pd.MultiIndex.from_product(
        [design.columns, expected_outputs], names=["parameter", "output"]
    )
    numeric = indices[["mu", "mu_star", "sigma", "mu_star_conf"]].to_numpy(float)
    if (
        features.index.has_duplicates
        or indices.index.has_duplicates
        or set(indices.index) != set(expected)
        or len(design.columns) != r["parameters"]
        or len(design) != r["points"]
        or not np.isfinite(numeric).all()
        or (indices[["mu_star", "sigma", "mu_star_conf"]] < 0).any().any()
        or not np.isfinite(features[["value", "scale", "weight"]].to_numpy(float)).all()
        or (features[["scale", "weight"]] <= 0).any().any()
    ):
        raise ValueError("niekompletne/niepoprawne indeksy lub cechy")
    return metadata, tables, features


def _check_pair(a, b, ta, tb):
    for name in [
        "fit_contract",
        "fit_prepared_sha256",
        "fit_best_sha256",
        "scope",
        "center",
        "bounds",
        "global_bounds",
        "versions",
    ]:
        if name not in a or name not in b or a[name] != b[name]:
            raise ValueError(f"niezgodny kontrakt: {name}")
    if a["report"]["days"] != b["report"]["days"]:
        raise ValueError("różne dni")
    for m in [a, b]:
        seeds = m["seeds"]
        if (
            not seeds
            or len(set(seeds)) != len(seeds)
            or any(type(s) is not int or s < 0 for s in seeds)
        ):
            raise ValueError("niepoprawne seedy")
    if set(a["seeds"]) & set(b["seeds"]):
        raise ValueError("grupy seedów muszą być rozłączne")
    for m in [a, b]:
        if not m.get("code"):
            raise ValueError("brak kontraktu runtime")
    # Only the diagnostic controller changed to support explicit DES overrides.
    for name, checksum in a["code"].items():
        if (
            name != "src/krakbus/calib/sensitivity.py"
            and b["code"].get(name) != checksum
        ):
            raise ValueError(f"niezgodny runtime: {name}")
    options = [
        {k: v for k, v in m["options"].items() if k != "evaluation_seeds"}
        for m in [a, b]
    ]
    if options[0] != options[1]:
        raise ValueError("różny projekt lub ustawienia Morrisa")
    for name in ["design.parquet", "physical.parquet", "inputs/objective.parquet"]:
        if not ta[name].equals(tb[name]):
            raise ValueError(f"różne wejścia: {name}")


def _effects(indices, features):
    scalar = indices.loc[indices.output.eq("distance")].set_index("parameter").mu_star
    detail = indices.loc[indices.output.str.startswith("feature/")].copy()
    detail["weight"] = detail.output.str.removeprefix("feature/").map(features.weight)
    influence = (detail.mu_star * detail.weight).groupby(detail.parameter).sum()
    return {"distance": scalar, "features": influence}


def render_comparison(rows, metadata, work):
    """Zapisuje wykresy zgodności dwóch rankingów czułości.

    Args:
        rows: Tabela wspólnych pozycji rankingów i efektów parametrów.
        metadata: Metadane pochodzenia i ustawień artefaktu.
        work: Katalog roboczy wykresów i odtworzonych plików.

    Returns:
        Mapowanie nazw artefaktów na pliki wykresów.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(14, 6), layout="constrained")
    labels = [",".join(map(str, m["seeds"])) for m in metadata]
    for ax, metric, title in zip(
        axes,
        ["distance", "features"],
        ["Wpływ na odległość d", "Ważony wpływ na cechy S"],
    ):
        subset = rows.loc[rows.metric.eq(metric)].copy()
        subset["mean_rank"] = (subset.rank_first + subset.rank_second) / 2
        selected = subset.sort_values(["mean_rank", "parameter"]).head(12).iloc[::-1]
        for i, row in enumerate(selected.itertuples()):
            ax.plot([row.rank_first, row.rank_second], [i, i], color="0.7", zorder=1)
        ax.scatter(
            selected.rank_first, np.arange(len(selected)), label=labels[0], zorder=2
        )
        ax.scatter(
            selected.rank_second,
            np.arange(len(selected)),
            label=labels[1],
            marker="s",
            zorder=2,
        )
        ax.set_yticks(np.arange(len(selected)), selected.parameter)
        ax.set(
            title=title,
            xlabel=f"Ranga wśród {len(subset)} parametrów (1 = największy efekt)",
        )
        ax.grid(axis="x", alpha=0.2)
        ax.legend(frameon=False)
    fig.suptitle(
        "Lokalny Morris: 12 parametrów według średniej rangi w dwóch grupach seedów\n"
        "Te same punkty i frozen objective; porównanie opisowe, bez CI parametrów",
        fontsize=10,
    )
    sources = {}
    for ext in ["png", "pdf"]:
        p = work / f"rank-stability.{ext}"
        fig.savefig(p, dpi=180)
        sources[p.name] = p
    plt.close(fig)
    return sources


def compare_reports(first, second, output, top_k=10):
    """Utrwala porównanie dwóch zakończonych raportów czułości.

    Args:
        first: Pierwszy raport lub ranking do porównania.
        second: Drugi raport lub ranking do porównania.
        output: Katalog docelowy artefaktów.
        top_k: Liczba czołowych parametrów rankingu.

    Returns:
        Metadane utworzonego raportu.

    Raises:
        ValueError: Raport jest niezmienny; użyj --verify lub nowego katalogu; wymagane
            różne raporty.
    """
    if output.exists():
        raise ValueError("raport jest niezmienny; użyj --verify lub nowego katalogu")
    if first.resolve() == second.resolve():
        raise ValueError("wymagane różne raporty")
    a, ta, features = _load_report(first)
    b, tb, _ = _load_report(second)
    _check_pair(a, b, ta, tb)
    effects = [_effects(t["indices.parquet"], features) for t in [ta, tb]]
    frames, metrics = [], {}
    for metric in ["distance", "features"]:
        rows, metrics[metric] = rank_metrics(
            effects[0][metric], effects[1][metric], top_k
        )
        frames.append(rows.assign(metric=metric))
    rankings = pd.concat(frames, ignore_index=True)
    report = {
        "status": "comparison_complete",
        "metrics": metrics,
        "seeds": [a["seeds"], b["seeds"]],
        "scope": "local",
        "partition": "calib",
        "freeze_performed": False,
        "warning": "Two seed groups at fixed trajectories; descriptive comparison, not convergence or parameter uncertainty.",
    }
    sources = {
        f"{i}/report.json": p / "snapshot.json" for i, p in enumerate([first, second])
    }
    sources["analysis.py"] = Path(__file__)
    tables = {"rankings.parquet": rankings}
    for i, t in enumerate([ta, tb]):
        tables |= {f"{i}/{name}": frame for name, frame in t.items()}
    with tempfile.TemporaryDirectory(prefix="krakbus-rank-stability-") as tmp:
        figures = render_comparison(rankings, [a, b], Path(tmp))
        result = create_snapshot(
            output.parent,
            output.name,
            {
                "report": report,
                "sources_sha256": [
                    sha256(p / "snapshot.json") for p in [first, second]
                ],
                "source_metadata": [a, b],
            },
            tables,
            sources | figures,
        )
    logger.info("Porównanie: %s", report)
    return result


def main(argv=None):
    """Uruchamia interfejs CLI: Opisowa zgodność lokalnego Morrisa między grupami seedów DES.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, nargs=2)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    if args.verify:
        logger.info(
            "SHA poprawne: %s", verify_snapshot(args.output)["metadata"]["report"]
        )
        return
    if args.reports is None:
        parser.error("wymagane --reports")
    top_k = yaml.safe_load(args.config.read_text())["calibration"][
        "sensitivity_stability"
    ]["top_k"]
    compare_reports(*args.reports, args.output, top_k)


if __name__ == "__main__":
    main()
