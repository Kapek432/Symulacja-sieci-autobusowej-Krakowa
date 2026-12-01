"""Analizuje spóźnienia linii na pięciu dobach GPS z zamrożonymi wejściami."""

import argparse
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from evaluate_shared_ablation import _read_day

from krakbus.calib.snapshot import sha256
from krakbus.calib.summary import KEY
from krakbus.validation.inputs import _observation

PROTOCOL = Path("configs/experiments/gps-delay-ranking.json")


def _metrics(frame):
    delay = frame.arr_delay_s.to_numpy()
    positive = np.maximum(delay, 0)
    return {
        "arrivals": len(frame),
        "trips": frame.trip_id.nunique(),
        "mean_late_s": positive.mean(),
        "signed_mean_s": delay.mean(),
        "median_late_s": np.median(positive),
        "p90_late_s": np.quantile(positive, 0.9),
        "over5_pct": 100 * (delay > 300).mean(),
        "over60_pct": 100 * (delay > 3600).mean(),
        "without_over60_s": positive[delay <= 3600].mean(),
    }


def _load(args, protocol):
    evaluation = json.loads(args.evaluation.read_text())
    if sha256(args.evaluation) != protocol["evaluation_sha256"]:
        raise ValueError("Zmieniony protokół źródłowy")
    observed, plans, audit, names = [], [], [], {}
    for day, source in evaluation["held_out"].items():
        _, plan, raw = _read_day(args.static, args.m6, day, source)
        if set(raw.service_date.astype(str)) != {day}:
            raise ValueError(f"Obce daty w {day}")
        plan["position"] = plan.groupby("trip_id").cumcount()
        plan["size"] = plan.groupby("trip_id").trip_id.transform("size")
        canonical = _observation(raw, plan)
        valid = canonical.loc[np.isfinite(canonical.arr_delay_s)].copy()
        raw_good = raw.loc[raw.arr_good & np.isfinite(raw.arr_delay_s)]
        audit.append(
            {
                "day": day,
                "raw_arrivals": len(raw_good),
                "canonical_arrivals": len(valid),
                "removed": len(raw_good) - len(valid),
            }
        )
        # Nazwy przystanków pochodzą z tego samego archiwum GTFS co plan doby.
        with zipfile.ZipFile(args.static / source["gtfs"]) as archive:
            stops = pd.read_csv(archive.open("stops.txt"), dtype={"stop_id": str})
            names.update(dict(zip(stops.stop_id, stops.stop_name, strict=True)))
        observed.append(canonical)
        plans.append(plan)
    return (
        pd.concat(observed, ignore_index=True),
        pd.concat(plans, ignore_index=True),
        audit,
        names,
    )


def _rank(arrivals, plan, protocol):
    records = [
        {"day": day, "route": route, **_metrics(group)}
        for (day, route), group in arrivals.groupby(["service_date", "route_id"])
    ]
    daily = pd.DataFrame(records)
    # Początek kursu ma odjazd, dlatego pokrycie liczymy dla przyjazdów od drugiego przystanku.
    scheduled = (
        plan.loc[plan.position.gt(0)].groupby(["service_date", "route_id"]).size()
    )
    supported = daily.loc[daily.arrivals.ge(protocol["min_arrivals_day"])].copy()
    supported["coverage_pct"] = [
        100 * n / scheduled.loc[(day, route)]
        for day, route, n in supported[["day", "route", "arrivals"]].itertuples(
            index=False
        )
    ]
    supported["daily_rank"] = supported.groupby("day").mean_late_s.rank(
        method="min", ascending=False
    )
    rank = supported.groupby("route").agg(
        days=("day", "nunique"),
        arrivals=("arrivals", "sum"),
        mean_late_s=("mean_late_s", "mean"),
        median_late_s=("median_late_s", "mean"),
        p90_late_s=("p90_late_s", "mean"),
        over5_pct=("over5_pct", "mean"),
        over60_pct=("over60_pct", "mean"),
        without_over60_s=("without_over60_s", "mean"),
        coverage_pct=("coverage_pct", "mean"),
        best_daily_rank=("daily_rank", "min"),
        worst_daily_rank=("daily_rank", "max"),
        top10_days=("daily_rank", lambda values: int(values.le(10).sum())),
    )
    rank = rank.loc[rank.days.ge(protocol["min_days"])].sort_values(
        "mean_late_s", ascending=False
    )
    return rank.reset_index(), daily, supported


def _profiles(observed, top, names, protocol):
    arrivals = observed.loc[
        observed.route_id.isin(top) & np.isfinite(observed.arr_delay_s)
    ].copy()
    arrivals["hour"] = (arrivals.arr_s // 3600 % 24).astype(int)
    profiles = []
    for (day, route, direction, hour), frame in arrivals.groupby(
        ["service_date", "route_id", "direction_id", "hour"]
    ):
        profiles.append(
            {
                "day": day,
                "route": route,
                "direction": direction,
                "hour": hour,
                **_metrics(frame),
            }
        )
    first = observed.loc[observed.position.eq(0) & np.isfinite(observed.dep_delay_s)]
    last = observed.loc[
        observed.position.eq(observed["size"] - 1) & np.isfinite(observed.arr_delay_s)
    ]
    terminal = first[
        KEY[:2] + ["route_id", "direction_id", "dep_delay_s", "dep_s"]
    ].merge(last[KEY[:2] + ["arr_delay_s"]], on=KEY[:2], validate="one_to_one")
    terminal = terminal.loc[terminal.route_id.isin(top)].copy()
    terminal["gain_s"] = terminal.arr_delay_s - terminal.dep_delay_s

    following = observed[KEY + ["arr_delay_s", "arr_s"]].rename(
        columns={
            "stop_sequence": "next_sequence",
            "arr_delay_s": "next_arrival_s",
            "arr_s": "next_planned_s",
        }
    )
    pairs = observed.loc[observed.route_id.isin(top)].merge(
        following, on=KEY[:2] + ["next_sequence"], validate="many_to_one"
    )
    pairs = pairs.loc[
        np.isfinite(pairs.dep_delay_s) & np.isfinite(pairs.next_arrival_s)
    ].copy()
    pairs["gain_s"] = pairs.next_arrival_s - pairs.dep_delay_s
    pairs["planned_s"] = pairs.next_planned_s - pairs.dep_s
    pairs["actual_s"] = pairs.planned_s + pairs.gain_s
    pairs["ends_trip"] = pairs.position.eq(pairs["size"] - 2)
    pairs = pairs.loc[pairs.actual_s.ge(0) & pairs.planned_s.ge(0)]
    segments = (
        pairs.groupby(["route_id", "stop_id", "to_stop"])
        .agg(
            n=("gain_s", "size"),
            days=("service_date", "nunique"),
            median_gain_s=("gain_s", "median"),
            mean_gain_s=("gain_s", "mean"),
            p90_gain_s=("gain_s", lambda values: values.quantile(0.9)),
            median_planned_s=("planned_s", "median"),
            median_actual_s=("actual_s", "median"),
            terminal_share_pct=("ends_trip", lambda values: 100 * values.mean()),
        )
        .reset_index()
    )
    segments = segments.loc[
        segments.n.ge(protocol["min_segment_pairs"])
        & segments.days.ge(protocol["min_days"])
    ].sort_values("median_gain_s", ascending=False)
    segments["from_name"] = segments.stop_id.astype(str).map(names)
    segments["to_name"] = segments.to_stop.astype(str).map(names)
    return pd.DataFrame(profiles), terminal, segments


def _plot(rank, daily, top, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    leading = rank.head(10).iloc[::-1]
    bars = axes[0].barh(
        leading.route.astype(str), leading.mean_late_s / 60, color="#16648c"
    )
    axes[0].bar_label(bars, fmt="%.1f", padding=3)
    axes[0].set(
        xlabel="Średnie spóźnienie [min]",
        ylabel="Linia",
        title="Największe średnie spóźnienia w GPS",
    )
    axes[0].margins(x=0.15)
    for route in top:
        frame = daily.loc[daily.route.eq(route)].sort_values("day")
        axes[1].plot(
            pd.to_datetime(frame.day).dt.strftime("%d.%m"),
            frame.mean_late_s / 60,
            "o-",
            label=str(route),
        )
    axes[1].set(
        xlabel="Doba obsługi",
        ylabel="Średnie spóźnienie [min]",
        title="Zmienność trzech najwyższych wyników",
    )
    axes[1].legend(title="Linia")
    for axis in axes:
        axis.grid(axis="x" if axis == axes[0] else "y", alpha=0.2)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main():
    """Zapisuje ranking, dane do diagnozy i identyfikację użytych źródeł."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--evaluation",
        type=Path,
        default=Path("configs/experiments/city-20261107/city-evaluation.json"),
    )
    parser.add_argument("--static", type=Path, default=Path("data/raw_A/static"))
    parser.add_argument(
        "--m6", type=Path, default=Path("data/processed/m6-20261107-v1")
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--figure", type=Path, required=True)
    args = parser.parse_args()
    protocol = json.loads(PROTOCOL.read_text())
    observed, plan, audit, names = _load(args, protocol)
    arrivals = observed.loc[np.isfinite(observed.arr_delay_s)]
    rank, daily, supported = _rank(arrivals, plan, protocol)
    top = rank.head(3).route.tolist()
    profiles, terminals, segments = _profiles(observed, top, names, protocol)
    terminal_summary = (
        terminals.groupby("route_id")
        .agg(
            n=("gain_s", "size"),
            median_start_s=("dep_delay_s", "median"),
            median_end_s=("arr_delay_s", "median"),
            median_gain_s=("gain_s", "median"),
            over5_start_pct=("dep_delay_s", lambda values: 100 * values.gt(300).mean()),
        )
        .reset_index()
    )
    args.out.mkdir(parents=True, exist_ok=True)
    tables = {
        "ranking": rank,
        "daily": daily,
        "supported": supported,
        "profiles": profiles,
        "terminals": terminals,
        "terminal_summary": terminal_summary,
        "segments": segments,
    }
    for name, frame in tables.items():
        frame.to_csv(args.out / f"{name}.csv", index=False)
    identity = {
        "protocol_sha256": sha256(PROTOCOL),
        "script_sha256": sha256(Path(__file__)),
        "audit": audit,
        "eligible_routes": len(rank),
        "top3": top,
        "outputs": {name: sha256(args.out / f"{name}.csv") for name in tables},
    }
    (args.out / "summary.json").write_text(json.dumps(identity, indent=2) + "\n")
    _plot(rank, daily, top, args.figure)


if __name__ == "__main__":
    main()
