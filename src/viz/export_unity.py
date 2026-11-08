"""export_unity.py: export bus positions for playback in Unity (contract: EXPORT.md).

Input: data/raw_A/vehicle_positions (logger) + GTFS schedule from data/raw_A/static.
Output: <out>.jsonl (one row = one vehicle report) and <out>.meta.json.

Delay is computed from positions and the schedule (ZTP TripUpdates carry no delays):
- STOPPED_AT (1) at stop s: veh_ts - scheduled arrival at s if early, veh_ts - scheduled
  departure from s if late, 0 during the scheduled dwell in between,
- en route to s (0, 2): scheduled time interpolated between departure from s-1 and
  arrival at s by straight-line distance to both stops.
Service date: today or yesterday (local time), whichever gives the smaller |delay|.
Vehicle waiting at the terminus before departure: layover=true, delay_s=null.
Trip missing from the schedule: delay_s=null, service_date=null (position still exported).

Examples:
  uv run src/viz/export_unity.py
  uv run src/viz/export_unity.py --from 2026-10-16T07:00 --to 2026-10-16T09:00 --routes 179,169,174
"""

import argparse
import glob
import json
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON, to_xz

SCHEMA_VERSION = 1
TZ = "Europe/Warsaw"
LAYOVER_RADIUS_M = 150  # this close to the 1st stop = still at the terminus (buses park away from the pole)

ROOT = Path(__file__).resolve().parents[2]


def hms(col):
    # reindex: an empty column (no matched trips) splits into zero columns
    """Przelicza GTFS HH:MM:SS na sekundy od początku dnia obsługi.

    Args:
        col: Seria tekstowych czasów, także z godziną większą od 23.

    Returns:
        Seria sekund zgodna z indeksem wejścia.
    """
    p = col.str.split(":", expand=True).reindex(columns=range(3)).astype(int)
    return p[0] * 3600 + p[1] * 60 + p[2]


def pick_gtfs(static_dir, first_ts):
    """Wybiera archiwum rozkładu według chwili pierwszego raportu.

    Args:
        static_dir: Katalog archiwów GTFS_KRK_A_*.zip.
        first_ts: Znacznik pierwszego raportu, porównywalny z UTC.

    Returns:
        Najnowszy ZIP nie późniejszy od raportu albo najstarszy ZIP z katalogu.

    Raises:
        SystemExit: Katalog nie zawiera pasującego archiwum.
    """
    zips = sorted(glob.glob(str(static_dir / "GTFS_KRK_A_*.zip")))
    if not zips:
        raise SystemExit(f"no schedule in {static_dir}")
    stamps = [re.search(r"_(\d{8}_\d{6})\.zip$", z).group(1) for z in zips]
    stamps = pd.to_datetime(stamps, format="%Y%m%d_%H%M%S").tz_localize("UTC")
    ok = [z for z, s in zip(zips, stamps) if s <= first_ts]
    return Path(ok[-1] if ok else zips[0])


def load_vp(raw, t_from, t_to, routes):
    """Wczytuje i filtruje raporty pozycji do eksportu GPS.

    Args:
        raw: Katalog surowych danych zawierający vehicle_positions.
        t_from: Początek przedziału z określoną strefą czasu albo None.
        t_to: Wyłączny koniec przedziału z określoną strefą czasu albo None.
        routes: Filtr linii; pusta wartość oznacza wszystkie.

    Returns:
        Raporty posortowane po czasie i pojeździe, bez braków kluczowych pól
        i duplikatów pary pojazd/czas.
    """
    vp = pd.read_parquet(
        raw / "vehicle_positions",
        columns=[
            "vehicle_id",
            "trip_id",
            "route_id",
            "lat",
            "lon",
            "bearing",
            "veh_ts",
            "current_stop_sequence",
            "current_status",
        ],
    )
    vp = vp.dropna(subset=["vehicle_id", "trip_id", "lat", "lon", "veh_ts"])
    vp = vp.drop_duplicates(["vehicle_id", "veh_ts"])
    if t_from is not None:
        vp = vp[vp["veh_ts"] >= int(t_from.timestamp())]
    if t_to is not None:
        vp = vp[vp["veh_ts"] < int(t_to.timestamp())]
    if routes:
        vp = vp[vp["route_id"].isin(routes)]
    for c in ("vehicle_id", "trip_id", "route_id"):
        vp[c] = vp[c].astype(str)
    return vp.sort_values(["veh_ts", "vehicle_id"]).reset_index(drop=True)


def load_schedule(zpath, trip_ids):
    """Wczytuje czasy i pozycje słupków wybranych kursów GTFS.

    Args:
        zpath: Ścieżka archiwum GTFS.
        trip_ids: Identyfikatory kursów obecnych w obserwacjach.

    Returns:
        Ramka czasów arr_s/dep_s w sekundach, kolejności przystanków
        i geograficznych współrzędnych słupków.
    """
    with zipfile.ZipFile(zpath) as z:
        st = pd.read_csv(
            z.open("stop_times.txt"),
            dtype=str,
            usecols=[
                "trip_id",
                "stop_sequence",
                "stop_id",
                "arrival_time",
                "departure_time",
            ],
            engine="pyarrow",
        )
        stops = pd.read_csv(
            z.open("stops.txt"), dtype=str, usecols=["stop_id", "stop_lat", "stop_lon"]
        )
    st = st[st["trip_id"].isin(trip_ids)].copy()
    st["stop_sequence"] = st["stop_sequence"].astype(int)
    st["arr_s"] = hms(st["arrival_time"])
    st["dep_s"] = hms(st["departure_time"])
    stops[["stop_lat", "stop_lon"]] = stops[["stop_lat", "stop_lon"]].astype(float)
    st = st.merge(stops, on="stop_id", how="left")
    return st[["trip_id", "stop_sequence", "arr_s", "dep_s", "stop_lat", "stop_lon"]]


def scheduled_offset(vp, st):
    """Wyznacza rozkładowy przedział czasu w miejscu raportu GPS.

    Args:
        vp: Raporty pozycji z current_stop_sequence i current_status.
        st: Rozkładowe czasy i pozycje przystanków wybranych kursów.

    Returns:
        Para granic lo/hi w sekundach doby oraz dep_origin/at_origin.
        W ruchu lo == hi; na przystanku przedział obejmuje planowy postój.
        dep_origin jest określone tylko dla raportów uznanych za pobyt
        na początkowej pętli.

    Przybliżenie czasu w ruchu opiera się na prostych odległościach do
    sąsiednich słupków, nie na długości łuku shapes.txt.
    """
    cur = st.rename(
        columns={
            "arr_s": "arr_cur",
            "dep_s": "dep_cur",
            "stop_lat": "lat_cur",
            "stop_lon": "lon_cur",
        }
    )
    prev = st.assign(stop_sequence=st["stop_sequence"] + 1).rename(
        columns={
            "arr_s": "arr_prev",
            "dep_s": "dep_prev",
            "stop_lat": "lat_prev",
            "stop_lon": "lon_prev",
        }
    )
    key = ["trip_id", "stop_sequence"]
    df = vp.rename(columns={"current_stop_sequence": "stop_sequence"})[key].copy()
    df["stop_sequence"] = (
        df["stop_sequence"].astype("Int64").astype(float).astype("Int64")
    )
    df = df.merge(cur, on=key, how="left").merge(prev, on=key, how="left")

    x, z = to_xz(vp["lat"].to_numpy(), vp["lon"].to_numpy())
    xc, zc = to_xz(df["lat_cur"].to_numpy(), df["lon_cur"].to_numpy())
    xp, zp = to_xz(df["lat_prev"].to_numpy(), df["lon_prev"].to_numpy())
    d_prev = np.hypot(x - xp, z - zp)
    d_cur = np.hypot(x - xc, z - zc)
    with np.errstate(invalid="ignore", divide="ignore"):
        # Udział pokonanego odcinka przybliżamy odległościami do dwóch słupków.
        frac = np.clip(d_prev / (d_prev + d_cur), 0, 1)
    between = df["dep_prev"].to_numpy() + frac * (
        df["arr_cur"].to_numpy() - df["dep_prev"].to_numpy()
    )

    stopped = (vp["current_status"] == 1).fillna(False).to_numpy()
    # the first stop of a trip has no previous stop: use that stop's schedule only
    at_stop = stopped | np.isnan(between)
    lo = np.where(at_stop, df["arr_cur"].to_numpy(), between)
    hi = np.where(at_stop, df["dep_cur"].to_numpy(), between)
    # vehicle at the origin terminus: at stop 1, or "en route" to stop 2 but still near stop 1
    first = df["trip_id"].map(st.groupby("trip_id")["stop_sequence"].min()).to_numpy()
    seq = df["stop_sequence"].to_numpy(dtype=float)
    on_first = seq == first
    at_origin = on_first | ((seq == first + 1) & (d_prev < LAYOVER_RADIUS_M))
    dep_origin = np.where(on_first, df["dep_cur"].to_numpy(), df["dep_prev"].to_numpy())
    dep_origin = np.where(at_origin, dep_origin, np.nan)
    return lo, hi, dep_origin, at_origin


def build(vp, st):
    """Buduje wiersze replayu GPS z przybliżonym opóźnieniem rozkładowym.

    Args:
        vp: Wybrane raporty GPS z czasem Unix w sekundach.
        st: Rozkładowe czasy i pozycje przystanków.

    Returns:
        Ramka pozycji z opóźnieniami w sekundach, pozycją lokalną w metrach
        i oznaczeniem postoju na pętli. Nieznane opóźnienia pozostają puste.

    Ten samodzielny eksporter wybiera heurystycznie bieżący lub poprzedni
    lokalny dzień według mniejszej rozbieżności czasu. Nie zastępuje to
    wersjonowanego dopasowania dni w krakbus.ingest.gtfs_versions.
    """
    sched, hi, dep_origin, at_origin = scheduled_offset(vp, st)
    local = pd.to_datetime(
        vp["veh_ts"].astype("int64"), unit="s", utc=True
    ).dt.tz_convert(TZ)
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    d0 = local.dt.normalize()
    d1 = (local - pd.Timedelta(days=1)).dt.normalize()
    mid0 = (d0 - epoch).dt.total_seconds().to_numpy()
    mid1 = (d1 - epoch).dt.total_seconds().to_numpy()
    ts = vp["veh_ts"].astype("int64").to_numpy()
    use0 = np.abs(ts - (mid0 + sched)) <= np.abs(ts - (mid1 + sched))
    mid = np.where(use0, mid0, mid1)
    t = ts - mid
    # early before arrival, 0 during the scheduled dwell, late after departure
    # Wewnątrz planowego postoju wynik jest zerowy; poza nim liczy się najbliższa granica.
    delay = t - np.clip(t, sched, hi)
    # before leaving the terminus a negative "delay" is just time to departure, not delay
    layover = at_origin & ((delay < 0) | (t < dep_origin))
    delay = np.where(layover, np.nan, delay)
    sim_time = np.where(np.isnan(sched), np.nan, ts - mid)

    x, z = to_xz(vp["lat"].to_numpy(), vp["lon"].to_numpy())
    # Pełna doba ma wiele raportów, ale tylko kilka różnych dat lokalnych.
    date_labels = {day: day.date().isoformat() for day in pd.concat([d0, d1]).unique()}
    service_date = np.where(use0, d0.map(date_labels), d1.map(date_labels))
    out = pd.DataFrame(
        {
            "t": ts,
            "sim_time_s": pd.array(sim_time, dtype="Int64"),
            "service_date": service_date,
            "vehicle_id": vp["vehicle_id"],
            "trip_id": vp["trip_id"],
            "route_id": vp["route_id"],
            "lat": vp["lat"].round(6),
            "lon": vp["lon"].round(6),
            "x": np.round(x, 1),
            "z": np.round(z, 1),
            "bearing": vp["bearing"],
            "status": vp["current_status"],
            "delay_s": pd.array(np.round(delay), dtype="Int64"),
            "layover": layover,
            "source": "obs",
        }
    )
    out.loc[np.isnan(sched), "service_date"] = None  # trip not in schedule
    return out


def parse_local(s):
    """Interpretuje argument czasu w strefie Europe/Warsaw.

    Args:
        s: Tekst czasu bez strefy lub pusta wartość.

    Returns:
        Timestamp z lokalną strefą albo None.
    """
    return pd.Timestamp(s).tz_localize(TZ) if s else None


def main():
    """Uruchamia samodzielny eksporter pozycji GPS do plików Unity."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, default=ROOT / "data" / "raw_A")
    ap.add_argument(
        "--out",
        type=Path,
        default=ROOT / "data" / "processed" / "unity_samples" / "obs",
    )
    ap.add_argument("--from", dest="t_from", help="local time, e.g. 2026-10-16T07:00")
    ap.add_argument("--to", dest="t_to", help="local time (exclusive)")
    ap.add_argument("--routes", help="comma-separated routes, e.g. 179,169")
    ap.add_argument("--run-id", default=None, help="default obs_<first timestamp>")
    a = ap.parse_args()

    routes = [r.strip() for r in a.routes.split(",")] if a.routes else None
    vp = load_vp(a.raw, parse_local(a.t_from), parse_local(a.t_to), routes)
    if vp.empty:
        raise SystemExit("no vehicle reports in the given range")
    first_ts = pd.Timestamp(int(vp["veh_ts"].min()), unit="s", tz="UTC")
    zpath = pick_gtfs(a.raw / "static", first_ts)
    st = load_schedule(zpath, set(vp["trip_id"]))
    out = build(vp, st)

    a.out.parent.mkdir(parents=True, exist_ok=True)
    jsonl = a.out.with_suffix(".jsonl")
    out.to_json(jsonl, orient="records", lines=True, force_ascii=False)
    run_id = a.run_id or f"obs_{first_ts.tz_convert(TZ):%Y%m%d_%H%M}"
    meta = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "seed": None,
        "source": "obs",
        "gtfs": zpath.name,
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON, "axes": "x=east m, z=north m"},
        "t_min": int(out["t"].min()),
        "t_max": int(out["t"].max()),
        "rows": len(out),
        "vehicles": int(out["vehicle_id"].nunique()),
        "routes": sorted(out["route_id"].unique().tolist()),
    }
    a.out.with_suffix(".meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False)
    )

    d = out["delay_s"].dropna()
    print(
        f"saved {jsonl}: {len(out)} rows, {meta['vehicles']} vehicles, schedule {zpath.name}"
    )
    print(
        f"delay computed for {len(d) / len(out):.1%} of rows,"
        f" layover before departure: {out['layover'].mean():.1%}"
    )
    if len(d):
        print(d.describe(percentiles=[0.05, 0.5, 0.95]).round(0).to_string())


if __name__ == "__main__":
    main()
