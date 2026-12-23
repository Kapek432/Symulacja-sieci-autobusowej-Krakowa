"""Porównuje propagację w GPS i DES oraz rankingi dla trzech amplitud tła."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import verify_snapshot
from krakbus.config import ROOT
from krakbus.sim.model import loop_departure

BINS = ["0-<5", "5-<10", "10-<15", "15+"]
PUBLIC = ROOT / "docs/benchmarks/final-v1"
ARCHIVE = ROOT / "data/processed/final-v1-extended-test"


def _classify(pairs, shift=0):
    """Przesuwa D z GPS o zadaną liczbę sekund na stałej próbie par."""
    d = pairs.end_delay_s + shift
    late = d.ge(600)
    forced = loop_departure(d, pairs.reserve_s, pairs.minimum, 0) >= 120
    return pairs.assign(
        gap=pd.cut(
            pairs.reserve_s, [0, 300, 600, 900, np.inf], labels=BINS, right=False
        ),
        gps_late=late,
        gps_hit=late & pairs.dep_delay_s.ge(120),
        forced=late & forced,
        rule=late * np.where(forced, 1.0, pairs["tail"]),
    )


def _counts(pairs, keys):
    return pairs.groupby(keys, observed=True).agg(
        n=("trip_id", "size"),
        gps_n=("gps_late", "sum"),
        gps_hits=("gps_hit", "sum"),
        rule_hits=("rule", "sum"),
        forced=("forced", "sum"),
        des_n=("des_late", "sum"),
        des_hits=("des_hit", "sum"),
    )


def _ratio(a, b):
    return np.divide(
        100.0 * a, b, out=np.full_like(a, np.nan, dtype=float), where=b > 0
    )


def _summary(daily, draws):
    totals = daily.sum().to_dict()
    boot = {c: daily[c].to_numpy()[draws].sum(axis=1) for c in daily}
    for data in [totals, boot]:
        for source in ["gps", "des", "rule"]:
            n = data["gps_n" if source == "rule" else source + "_n"]
            if source != "rule":
                data[source + "_late_pct"] = _ratio(n, data["n"])
            data[source + "_pct"] = _ratio(data[source + "_hits"], n)
            if source != "gps":
                data[source + "_diff_pp"] = data[source + "_pct"] - data["gps_pct"]
    for source in ["rule", "des"]:
        delta = boot[source + "_diff_pp"]
        valid = delta[np.isfinite(delta)]
        totals[source + "_empty"] = len(draws) - len(valid)
        bounds = np.quantile(valid, [0.025, 0.975]) if len(valid) else [np.nan, np.nan]
        totals[source + "_lo_pp"], totals[source + "_hi_pp"] = bounds
    return {key: float(value) for key, value in totals.items()}


def _propagation(pairs, days, out):
    reference = pd.read_csv(PUBLIC / "propagation-test-summary.csv")
    published = reference.loc[
        reference.group.eq("ordinary")
        & reference.mode_name.eq("chronological_vehicle")
        & reference.end_delay_bin_min.eq("10+")
    ].set_index(["scope", "reserve_bin_min"])
    if len(days) != 10 or set(pairs.service_date) != set(days) or len(pairs) != 45154:
        raise ValueError("Niepełny zbiór par ze zwykłych dób TEST")
    if pairs.duplicated(["service_date", "trip_id"]).any():
        raise ValueError("Powtórzona para kursów")
    draws = np.random.default_rng(421).integers(len(days), size=(10000, len(days)))
    full = _classify(pairs)
    lines = _counts(full.loc[full.gap.eq("10-<15")], ["route_id"])
    lines["excess"] = lines.rule_hits - lines.gps_hits
    lines = lines.sort_values("excess", ascending=False)
    lines.to_csv(out / "by-route.csv", float_format="%.8f")
    samples = {
        "all": full,
        "without_704": full.loc[full.route_id.ne("704") & full.prev_route_id.ne("704")],
        "consecutive": full.loc[full.observed_consecutive],
        "earlier_30s": _classify(pairs, -30),
        "later_30s": _classify(pairs, 30),
    }
    for line in lines.head(3).index:
        samples["exclude_next_" + line] = full.loc[full.route_id.ne(line)]
    daily, summary = [], []
    grid = pd.MultiIndex.from_product([days, BINS], names=["service_date", "gap"])
    for scope, sample in samples.items():
        counts = _counts(sample, ["service_date", "gap"]).reindex(grid, fill_value=0)
        daily.append(counts.reset_index().assign(scope=scope))
        for gap in BINS:
            row = _summary(counts.xs(gap, level="gap"), draws)
            if scope in ["all", "without_704"]:
                ref = published.loc[scope, gap]
                np.testing.assert_equal(
                    [row["gps_n"], row["gps_hits"]], [ref.n_pairs, ref.n_delayed]
                )
            summary.append(dict(scope=scope, gap=gap, **row))
    pd.concat(daily).to_csv(
        out / "propagation-daily.csv", index=False, float_format="%.8f"
    )
    pd.DataFrame(summary).to_csv(
        out / "propagation.csv", index=False, float_format="%.8f"
    )


def _rankings(shocks, root, out):
    fields = ["direct_trips", "downstream_trips", "last_impact_after_end_s"]
    keys = ["day", "id", "dose_s", "seed"]
    path = root / "scenario-disruptions/partitions/summary"
    verify_snapshot(path)
    original = pd.read_parquet(path / "pairs.parquet").set_index(keys).sort_index()
    full = shocks.loc[shocks.amplitude.eq(1)].set_index(keys).sort_index()
    if set(shocks.amplitude) != {0.0, 0.5, 1.0}:
        raise ValueError("Brak wariantu amplitudy lub nieznany wariant")
    for _, sample in shocks.groupby("amplitude"):
        pd.testing.assert_index_equal(
            sample.set_index(keys).sort_index().index, original.index
        )
    pd.testing.assert_frame_equal(
        full[fields],
        original[fields],
        check_dtype=False,
        atol=1e-6,
        rtol=0,
        check_exact=False,
    )
    avg = shocks.groupby(["amplitude", "dose_s", "id"])[fields].mean().reset_index()
    published = pd.read_csv(PUBLIC / "disruptions-summary.csv")
    avg = avg.merge(
        published[["dose_s", "id", "location", "downstream_trips"]].rename(
            columns={"downstream_trips": "reference"}
        ),
        on=["dose_s", "id"],
        validate="many_to_one",
    )
    np.testing.assert_allclose(
        avg.loc[avg.amplitude.eq(1), "reference"],
        avg.loc[avg.amplitude.eq(1), "downstream_trips"],
    )
    group = avg.groupby(["dose_s", "amplitude"])
    avg["rank"] = group.downstream_trips.rank(ascending=False)
    avg["rank_full"] = group.reference.rank(ascending=False)
    avg["spearman"] = np.nan
    for _, rows in group:
        if rows["rank"].nunique() > 1 and rows.rank_full.nunique() > 1:
            avg.loc[rows.index, "spearman"] = rows["rank"].corr(rows.rank_full)
    avg.sort_values(["dose_s", "amplitude", "rank"]).to_csv(
        out / "rankings.csv", index=False, float_format="%.8f"
    )


def _publish(root, source, out):
    days = verify_snapshot(root / "cohort-inputs")["metadata"]["cohorts"]["test"]
    out.mkdir(parents=True, exist_ok=True)

    def read(name):
        return pd.concat(
            [pd.read_parquet(source / f"{day}-{name}.parquet") for day in days],
            ignore_index=True,
        )

    _propagation(read("pairs"), days, out)
    _rankings(read("shocks"), root, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ARCHIVE)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "docs/benchmarks/post-test"
    )
    args = parser.parse_args()
    _publish(args.root, args.source, args.output)
