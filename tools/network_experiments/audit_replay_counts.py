"""Audyt dobowych liczników sceny BusReplayComparisonCity."""

import argparse
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.ingest.raw import VP_COLS, PartitionCache, list_partitions, window_dates

matplotlib.use("Agg")
from matplotlib import dates as mdates
from matplotlib import pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unity"))
from export_gps_positions import TZ, build, load_schedule

GAP_S = 120
SOURCES = {"gps": "obs-city.jsonl", "des": "city-m6-replay.jsonl"}
STOP_KEY = ["trip_id", "stop_sequence", "stop_id"]


def count_recent(reports, times):
    """Liczba unikalnych ID z co najmniej jednym raportem veh_ts w [t-120, t]."""
    delta = np.zeros(len(times) + 1, dtype=int)
    for _, vehicle in reports.groupby("vehicle_id", sort=False):
        seconds = np.sort(vehicle.veh_ts.unique().astype("int64"))
        # Kolejne raporty, których okna się stykają, tworzą jeden okres pokrycia.
        split = np.flatnonzero(np.diff(seconds) > GAP_S + 1) + 1
        lo = np.searchsorted(times, seconds[np.r_[0, split]], side="left")
        hi = np.searchsorted(
            times, seconds[np.r_[split - 1, len(seconds) - 1]] + GAP_S, side="right"
        )
        np.add.at(delta, lo, 1)
        np.add.at(delta, hi, -1)
    return delta.cumsum()[:-1]


def audit_raw(raw, gtfs, meta, times):
    """Zagnieżdżone etapy przygotowania GPS w ostatnich 120 s przed każdą chwilą."""
    day = meta["service_date"]
    columns = [*VP_COLS, "route_id", "bearing"]
    positions = PartitionCache(list_partitions(raw / "vehicle_positions"), columns)
    vp = positions.window(window_dates(day))
    vp = vp.loc[vp.veh_ts.between(times[0] - GAP_S, times[-1]) & vp.vehicle_id.notna()]
    scoped = vp.loc[vp.route_id.isin(meta["routes"])]
    # Eksporter najpierw odrzuca braki i rozstrzyga duplikaty, potem filtruje linie.
    ready = vp.dropna(subset=["trip_id", "lat", "lon"]).drop_duplicates(
        ["vehicle_id", "veh_ts"]
    )
    ready = ready.loc[
        ready.route_id.isin(meta["routes"])
        & ready.veh_ts.ge(int(np.floor(meta["t_min"])))
        & ready.veh_ts.lt(int(np.ceil(meta["t_max"])))
    ].reset_index(drop=True)
    joined = build(ready, load_schedule(gtfs, set(ready.trip_id)))
    mask = joined.service_date.notna()
    stages = {
        "gps_reported_120s": vp,
        "gps_scope_120s": scoped,
        "gps_eligible_120s": ready,
        "gps_schedule_120s": ready.loc[mask],
        "gps_service_day_120s": ready.loc[joined.service_date.eq(day)],
    }
    return pd.DataFrame(
        {key: count_recent(value, times) for key, value in stages.items()}
    )


def count_tracks(path, times, source):
    """Odtwarza stany VehicleTrack.Sample przed zastosowaniem filtra wysokości."""
    fields = ["sample", "gap", "hidden", "outside"]
    totals = np.zeros((len(fields), len(times)), dtype=int)
    for _, vehicle in pd.read_json(
        path, lines=True, precise_float=True, dtype={"vehicle_id": str}
    ).groupby("vehicle_id", sort=False):
        rows = vehicle.sort_values("t", kind="stable")
        stamps = rows.t.to_numpy()
        flags = (
            rows.visible.to_numpy(bool)
            if "visible" in rows
            else np.ones(len(rows), dtype=bool)
        )
        left = np.searchsorted(stamps, times, side="right") - 1
        outside = (left < 0) | (times > stamps[-1])
        left = np.maximum(left, 0)
        hidden = ~outside & ~flags[left]
        gap = (
            ~outside
            & ~hidden
            & ((stamps[np.minimum(left + 1, len(stamps) - 1)] - stamps[left]) > GAP_S)
        )
        totals += [~(outside | hidden | gap), gap, hidden, outside]
    return pd.DataFrame(totals.T, columns=[f"{source}_{field}" for field in fields])


def pair_events(observed, simulated):
    """Porównuje przedziały pomiędzy sąsiednimi przystankami oraz postoje w trakcie kursu."""
    plan = simulated.sort_values(["trip_id", "stop_sequence"])
    obs = observed.loc[~observed.duplicated(STOP_KEY, keep=False)]
    paired = plan.merge(
        obs, how="left", on=STOP_KEY, suffixes=("_des", "_gps"), validate="one_to_one"
    )
    nxt = paired.shift(-1)
    has_leg = paired.trip_id.eq(nxt.trip_id)
    same_vehicle = paired.vehicle_id_gps.eq(nxt.vehicle_id_gps)
    gps_travel = nxt.arr_ts_gps - paired.dep_ts_gps
    des_travel = nxt.arr_ts_des - paired.dep_ts_des
    travel_ok = (
        has_leg
        & same_vehicle
        & paired.dep_good.eq(True)
        & nxt.arr_good.eq(True)
        & gps_travel.gt(0)
    )
    # Pierwszy i ostatni przystanek nie dają porównywalnego postoju w trakcie kursu.
    interior = has_leg & paired.trip_id.eq(paired.trip_id.shift())
    gps_dwell = paired.dep_ts_gps - paired.arr_ts_gps
    des_dwell = paired.dep_ts_des - paired.arr_ts_des
    dwell_ok = interior & paired.arr_good.eq(True) & paired.dep_good.eq(True)
    out = {}
    for kind, mask, total, gps, des in (
        ("travel", travel_ok, has_leg, gps_travel, des_travel),
        ("dwell", dwell_ok, interior, gps_dwell, des_dwell),
    ):
        if not mask.any():
            raise ValueError(f"Brak porównywalnych przedziałów: {kind}.")
        residual = (des - gps)[mask]
        out[kind] = {
            "eligible": int(total.sum()),
            "paired": int(mask.sum()),
            "trips": int(paired.loc[mask, "trip_id"].nunique()),
            "gps_median_s": float(gps[mask].median()),
            "des_median_s": float(des[mask].median()),
            "signed_median_s": float(residual.median()),
            "mae_s": float(residual.abs().mean()),
            "p90_abs_s": float(residual.abs().quantile(0.9)),
        }
    out["simulated_trips"] = int(plan.trip_id.nunique())
    out["ambiguous_observed_stop_keys"] = int(
        observed.loc[observed.duplicated(STOP_KEY, keep=False), STOP_KEY]
        .drop_duplicates()
        .shape[0]
    )
    return out


def plot_counts(counts, path):
    """Rysuje liczniki Unity, kategorie replayu i etapy ograniczania raportów GPS."""
    minute = counts.loc[counts.t.mod(60).eq(0)]
    x = pd.to_datetime(minute.t, unit="s", utc=True).dt.tz_convert(TZ)
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, layout="constrained")
    fig.suptitle("Autobusy w miejskim odtwarzaniu GPS i DES")
    for source, color, label in [("gps", "#0072B2", "GPS"), ("des", "#B44100", "DES")]:
        axes[0].plot(x, minute[f"{source}_visible"], color=color, label=label)
        axes[1].plot(
            x, minute[f"{source}_run"], color=color, label=f"{label} bez flagi postoju"
        )
        axes[1].plot(
            x,
            minute[f"{source}_layover"],
            "--",
            color=color,
            label=f"{label} z flagą postoju",
        )
    for column, label in [
        ("gps_reported_120s", "Z raportem GPS"),
        ("gps_scope_120s", "W zakresie linii DES"),
        ("gps_schedule_120s", "Dopasowane do rozkładu"),
        ("gps_service_day_120s", "Z właściwego dnia obsługi"),
    ]:
        axes[2].plot(x, minute[column], label=label)
    for ax, title in zip(
        axes,
        (
            "Liczniki w scenie",
            "Skład liczników w scenie",
            "Raporty GPS w poprzednich 120 s",
        ),
        strict=True,
    ):
        ax.set_title(title, loc="left")
        ax.set_ylabel("Pojazdy / bloki")
        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.25)
        ax.legend(loc="upper right", ncols=2, fontsize=8)
    axes[-1].set_xlabel("Czas lokalny (Europe/Warsaw)")
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=TZ))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "raw", "replay", "observed", "unity", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()

    metadata = {}
    for source, name in SOURCES.items():
        path = args.bundle / name
        meta = json.loads(path.with_suffix(".meta.json").read_text())
        if sha256(path) != meta["sha256"]:
            raise ValueError(f"Niezgodny skrót: {path}.")
        metadata[source] = meta
    gps, des = metadata["gps"], metadata["des"]
    run = json.loads((args.replay / "run.json").read_text())
    gtfs = args.raw / "static" / Path(des["gtfs"]).name
    events = args.replay / "preview-events.parquet"
    if gps["service_date"] != des["service_date"] or gps["gtfs"] != des["gtfs"]:
        raise ValueError("Warstwy mają różne doby lub rozkłady.")
    if sha256(gtfs) != run["gtfs_sha256"] or sha256(events) != des["events_sha256"]:
        raise ValueError("Niezgodna migawka GTFS lub zdarzeń DES.")

    unity = pd.read_csv(args.unity).sort_values("t").reset_index(drop=True)
    times = unity.t.to_numpy(dtype=int)
    start = max(gps["t_min"], des["t_min"])
    end = min(gps["t_max"], des["t_max"])
    minute_grid = np.arange(int(np.ceil(start / 60)) * 60, int(end) + 1, 60)
    if unity.t.duplicated().any() or not np.array_equal(
        times[times % 60 == 0], minute_grid
    ):
        raise ValueError(
            "Próbki Unity muszą pokrywać pełną wspólną oś odtwarzania co minutę."
        )
    counts = pd.concat([unity, audit_raw(args.raw, gtfs, des, times)], axis=1)
    for source, name in SOURCES.items():
        track = count_tracks(args.bundle / name, times, source)
        if not track[f"{source}_sample"].equals(unity[f"{source}_sample"]):
            raise ValueError(f"Rozbieżność próbkowania trajektorii {source}.")
        counts = counts.join(track.drop(columns=f"{source}_sample"))
        visible = counts[f"{source}_run"] + counts[f"{source}_layover"]
        actual = counts[f"{source}_unity"]
        if not (
            visible == counts[f"{source}_sample"] - counts[f"{source}_terrain"]
        ).all():
            raise ValueError(f"Niepełne rozbicie licznika {source}.")
        if (
            actual.notna().sum() < 3
            or not actual.dropna().eq(visible[actual.notna()]).all()
        ):
            raise ValueError(f"Za mało zgodnych pomiarów licznika Unity: {source}.")
        counts[f"{source}_visible"] = visible
    counts.insert(
        1, "local_time", pd.to_datetime(counts.t, unit="s", utc=True).dt.tz_convert(TZ)
    )

    obs = pd.read_parquet(args.observed)
    sim = pd.read_parquet(events)
    obs = obs.loc[
        obs.service_date.eq(des["service_date"])
        & obs.gtfs_stamp.eq(gtfs.stem.removeprefix("GTFS_KRK_A_"))
    ]
    pairs = pair_events(obs, sim)
    output = args.out
    output.mkdir(parents=True, exist_ok=False)
    counts.to_csv(output / "counts.csv", index=False)
    plot_counts(counts, output / "counts.png")
    summary = {
        "service_date": des["service_date"],
        "timezone": TZ,
        "minute_points": len(minute_grid),
        "unity_fleet_checks": int(counts.gps_unity.notna().sum()),
        "inputs_sha256": {
            **{source: meta["sha256"] for source, meta in metadata.items()},
            "unity_counts": sha256(args.unity),
            "observed_events": sha256(args.observed),
            "simulated_events": des["events_sha256"],
            "gtfs": run["gtfs_sha256"],
        },
        "paired_stop_events": pairs,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
