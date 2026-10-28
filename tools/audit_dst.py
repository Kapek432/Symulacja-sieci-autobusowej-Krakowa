"""Odtwarzalna kontrola rzeczywistych danych wokół zmiany czasu (issue #17).

Uruchom z katalogu repozytorium: uv run tools/audit_dst.py.
Nie modyfikuje danych wejściowych, parametrów ani podziału calib/valid.
"""

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.observed.manifest import manifest_hash

PROCESSED = Path("data/processed")
TZ = "Europe/Warsaw"
DAYS = [f"2026-10-{day:02d}" for day in range(18, 28)]


def clock_quantiles(series):
    """Brak timestampu źródłowego raportuj jako null, nie zero ani NaN."""
    return [
        float(x) if pd.notna(x) else None for x in series.quantile([0.05, 0.5, 0.95])
    ]


def describe_delays(frame):
    """Podsumuj opóźnienia w sekundach bez odcinania ogonów."""
    delay = frame.arr_delay_s.dropna().astype(float)
    return {
        "n": len(frame),
        "n_delay": len(delay),
        "median_s": float(delay.median()) if len(delay) else None,
        "q05_s": float(delay.quantile(0.05)) if len(delay) else None,
        "q95_s": float(delay.quantile(0.95)) if len(delay) else None,
        "abs_ge_1800_n": int(delay.abs().ge(1800).sum()),
        "near_plus_hour_n": int(delay.between(3300, 3900).sum()),
        "near_minus_hour_n": int(delay.between(-3900, -3300).sum()),
    }


def main():
    """Zapisz mały raport JSON z lokalnych Parquetów i rejestru dni."""
    registry = pd.read_csv(PROCESSED / "days.csv", keep_default_na=False).set_index(
        "service_date"
    )
    report = {
        "base_commit": subprocess.check_output(
            [
                "git",
                "-c",
                f"safe.directory={Path.cwd().as_posix()}",
                "rev-parse",
                "HEAD",
            ],
            text=True,
        ).strip(),
        "manifest_hash": manifest_hash(PROCESSED / "manifest.json"),
        "manifest_sha256": hashlib.sha256(
            (PROCESSED / "manifest.json").read_bytes()
        ).hexdigest(),
        "timezone": TZ,
        "days": {},
        "raw_local_days": {},
        "repeated_hour_snapshots": {},
        "input_sha256": {},
        "raw_timestamp_hours_utc": {},
        "future_vehicle_timestamp_examples": [],
    }
    paths = [
        Path("configs/config.yaml"),
        Path("configs/days_split.yaml"),
        Path("configs/special_days.yaml"),
        Path(__file__),
        Path("sandbox/gtfs-experiments/logger_autobusy.py"),
        Path("src/krakbus/ingest/gtfs_versions.py"),
        Path("src/krakbus/observed/events.py"),
        *sorted(Path("data/raw_A/static").glob("*.zip")),
    ]
    for path in paths:
        with path.open("rb") as stream:
            report["input_sha256"][
                path.resolve().relative_to(Path.cwd()).as_posix()
            ] = hashlib.file_digest(stream, "sha256").hexdigest()
    for day in DAYS:
        frame = pd.read_parquet(PROCESSED / "events" / f"{day}.parquet")
        for kind in ("events", "chains"):
            path = PROCESSED / kind / f"{day}.parquet"
            with path.open("rb") as stream:
                report["input_sha256"][path.as_posix()] = hashlib.file_digest(
                    stream, "sha256"
                ).hexdigest()
        local = pd.to_datetime(frame.arr_ts, unit="s", utc=True).dt.tz_convert(TZ)
        # arr_ok zależy od niepewności, a nie od wartości opóźnienia.
        # Raportujemy też wszystkie zdarzenia, żeby nie ukrywać anomalii filtrem.
        good = frame.loc[frame.arr_ok]
        night = frame.loc[local.dt.hour.lt(5)]
        hourly = []
        hour_key = local.dt.strftime("%Y-%m-%dT%H%z")
        for key, group in frame.groupby(hour_key):
            hourly.append(
                {
                    "local_hour": key,
                    "all": describe_delays(group),
                    "arr_ok": describe_delays(group.loc[group.arr_ok]),
                }
            )
        report["days"][day] = {
            "registry": registry.loc[day].to_dict(),
            "all": describe_delays(frame),
            "arr_ok": describe_delays(good),
            "night_00_05_all": describe_delays(night),
            "night_00_05_arr_ok": describe_delays(night.loc[night.arr_ok]),
            "gtfs_after_24h": describe_delays(frame.loc[frame.arr_s.ge(86400)]),
            "route_179_arr_ok": describe_delays(good.loc[good.route_id.eq("179")]),
            "hourly_all": hourly,
            "service_dates": sorted(frame.service_date.unique().tolist()),
            "gtfs_stamps": sorted(frame.gtfs_stamp.dropna().unique().tolist()),
        }

    # Odczyt fetched_at, nie nazw plików: partycje są UTC, doba lokalna ma 25 h.
    for feed in ("vehicle_positions", "trip_updates"):
        times = []
        clocks = []
        for day in (
            "2026-10-23",
            "2026-10-24",
            "2026-10-25",
            "2026-10-26",
            "2026-10-27",
        ):
            for path in sorted(Path(f"data/raw_A/{feed}/date={day}").glob("*.parquet")):
                stamp = "veh_ts" if feed == "vehicle_positions" else "tu_ts"
                columns = ["fetched_at", "feed_ts", stamp, "vehicle_id", "trip_id"]
                raw = pd.read_parquet(path, columns=columns)
                times.append(raw.fetched_at)
                # Formatuj tylko okno diagnostyczne, nie miliony rekordów pięciu dób.
                selected = raw.fetched_at.ge(
                    pd.Timestamp("2026-10-24T21:00:00Z").timestamp()
                ) & raw.fetched_at.lt(pd.Timestamp("2026-10-25T06:00:00Z").timestamp())
                if selected.any():
                    subset = raw.loc[selected].copy()
                    subset["utc_hour"] = pd.to_datetime(
                        subset.fetched_at, unit="s", utc=True
                    ).dt.strftime("%Y-%m-%dT%H")
                    subset["source_file"] = path.as_posix()
                    clocks.append(subset)
        clock = pd.concat(clocks, ignore_index=True)
        clock["age_s"] = clock.fetched_at - clock[stamp]
        clock["header_age_s"] = clock.fetched_at - clock.feed_ts
        clock_hours = []
        for hour, group in clock.groupby("utc_hour"):
            clock_hours.append(
                {
                    "utc_hour": hour,
                    "n_rows": len(group),
                    "n_source_timestamp": int(group[stamp].notna().sum()),
                    "age_q05_median_q95_s": clock_quantiles(group.age_s),
                    "header_age_q05_median_q95_s": clock_quantiles(group.header_age_s),
                    "timestamp_future_3300_3900_s_n": int(
                        group.age_s.between(-3900, -3300).sum()
                    ),
                }
            )
        report["raw_timestamp_hours_utc"][feed] = clock_hours
        if feed == "vehicle_positions":
            examples = clock.loc[clock.age_s.between(-3900, -3300)].head(5)
            report["future_vehicle_timestamp_examples"] = examples.to_dict("records")
        seconds = np.unique(pd.concat(times, ignore_index=True).dropna().to_numpy())
        local = pd.to_datetime(seconds, unit="s", utc=True).tz_convert(TZ)
        summaries = {}
        for day in ("2026-10-24", "2026-10-25", "2026-10-26", "2026-10-27"):
            start = pd.Timestamp(day, tz=TZ)
            end = start + pd.DateOffset(days=1)
            selected = seconds[
                (seconds >= start.timestamp()) & (seconds < end.timestamp())
            ]
            boundaries = np.concatenate(
                [[start.timestamp()], selected, [end.timestamp()]]
            )
            summaries[day] = {
                "local_day_hours": (end.timestamp() - start.timestamp()) / 3600,
                "snapshots": len(selected),
                "first_utc": pd.Timestamp(selected[0], unit="s", tz="UTC").isoformat(),
                "last_utc": pd.Timestamp(selected[-1], unit="s", tz="UTC").isoformat(),
                "max_gap_with_day_edges_s": float(np.diff(boundaries).max()),
                "gaps_over_120_s": int((np.diff(boundaries) > 120).sum()),
            }
        report["raw_local_days"][feed] = summaries
        repeated = local[
            (local.strftime("%Y-%m-%d") == "2026-10-25") & (local.hour == 2)
        ]
        report["repeated_hour_snapshots"][feed] = {
            key: int(value)
            for key, value in pd.Series(repeated.strftime("%Y-%m-%dT%H%z"))
            .value_counts()
            .items()
        }
    output = Path("docs/benchmarks/dst_audit_2026-10-27.json")
    output.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
            default=lambda x: int(x),
        )
        + "\n",
        encoding="utf-8",
    )
    print(output)


if __name__ == "__main__":
    main()
