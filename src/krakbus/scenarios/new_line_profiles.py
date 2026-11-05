"""Profile planowe dawców i geometria hipotetycznej linii S6."""

import re
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.scenarios.protocol import read_yaml
from krakbus.sim.network import Network


def load_new_line_design(path: Path) -> dict:
    """Wczytuje geometrię S6 i deklaracje niezmiennych źródeł.

    Args:
        path: YAML protokołu z model, calib_days, days, pieces i directions.

    Returns:
        Projekt z identyfikatorami słupków zachowanymi jako napisy.

    Raises:
        ValueError: Brak SHA źródła, niespójne kierunki lub fragmenty.
    """
    raw = read_yaml(Path(path))
    if raw.get("schema") != "m5-new-line-v1" or raw.get("route_id") != "S6-AGH-ARENA":
        raise ValueError("niepoprawny projekt nowej linii")
    for name in ("training", "evaluation", "registry"):
        if not re.fullmatch(r"[0-9a-f]{64}", raw["model"][name]["sha256"]):
            raise ValueError("brak SHA źródła")
    if set(raw["days"]) & set(raw["calib_days"]):
        raise ValueError("przeciek valid do calib")
    for direction in ("0", "1"):
        item = raw["directions"][direction]
        seq, donors = [], []
        for name in item["pieces"]:
            piece = raw["pieces"][name]
            stops = piece["stops"]
            if len(stops) < 2 or any(not isinstance(x, str) for x in stops):
                raise ValueError("niepoprawne słupki")
            if seq and seq[-1] != stops[0]:
                raise ValueError("nieciągłe fragmenty")
            seq.extend(stops if not seq else stops[1:])
            donors.extend([piece["donor"]] * (len(stops) - 1))
        if len(seq) != 21 or item["stops"] != seq:
            raise ValueError("niepoprawna sekwencja kierunku")
        item["donors"] = donors
    a, b = (raw["directions"][x]["stops"] for x in ("0", "1"))
    if (a[0], a[-1], b[0], b[-1]) != ("7423", "11514", "11514", "7423"):
        raise ValueError("niezgodne terminale")
    return raw


def build_donor_profiles(
    networks: dict[str, Network], pieces: dict[str, dict], *, bin_s: int = 7200
) -> pd.DataFrame:
    """Wyznacza dzienne mediany jazdy i postoju z sąsiednich zdarzeń planu.

    Args:
        networks: Wyłącznie dni calib, z pełnymi sieciami dawców.
        pieces: Nazwa fragmentu -> donor (route_id) i uporządkowane stops.
        bin_s: Szerokość przedziału [s], liczonego od 07:00 w oknie 07-19.

    Returns:
        Ramka donor/from_stop/to_stop/bin_start_s/travel_s/dwell_s/source_days,
        bin_s i fallback. Czas jazdy i postoju podany w sekundach. Dni mają
        jednakową wagę niezależnie od liczby kursów.

    Raises:
        ValueError: Brak całej krawędzi, niepoprawny czas lub szerokość przedziału.
    """
    if not isinstance(bin_s, int) or bin_s <= 0:
        raise ValueError("niepoprawny przedział")
    required = {
        (str(p["donor"]), a, b)
        for p in pieces.values()
        for a, b in zip(p["stops"], p["stops"][1:])
    }
    samples = []
    for day, net in networks.items():
        st = net.stop_times.sort_values(["trip_id", "stop_sequence"]).copy()
        group = st.groupby("trip_id", sort=False)
        st["to_stop"] = group.stop_id.shift(-1)
        st["travel_s"] = group.arr_s.shift(-1) - st.dep_s
        st["dwell_s"] = st.dep_s - st.arr_s
        st["donor"] = st.trip_id.map(net.trips.route_id).astype(str)
        for row in st.itertuples():
            key = (row.donor, str(row.stop_id), str(row.to_stop))
            if key not in required or not 25200 <= row.dep_s < 68400:
                continue
            if (
                not np.isfinite([row.travel_s, row.dwell_s]).all()
                or min(row.travel_s, row.dwell_s) < 0
            ):
                raise ValueError("niepoprawny czas dawcy")
            samples.append(
                {
                    "day": day,
                    "donor": key[0],
                    "from_stop": key[1],
                    "to_stop": key[2],
                    "bin_start_s": 25200 + int((row.dep_s - 25200) // bin_s) * bin_s,
                    "travel_s": row.travel_s,
                    "dwell_s": row.dwell_s,
                }
            )
    columns = ["donor", "from_stop", "to_stop", "bin_start_s"]
    if not samples:
        raise ValueError("brak profili dawców")
    frame = pd.DataFrame(samples)
    daily = frame.groupby([*columns, "day"], as_index=False)[
        ["travel_s", "dwell_s"]
    ].median()
    profiles = daily.groupby(columns, as_index=False)[["travel_s", "dwell_s"]].median()
    days = daily.groupby(columns).day.agg(lambda x: ",".join(sorted(x.unique())))
    profiles = profiles.merge(
        days.rename("source_days"), on=columns, validate="one_to_one"
    )
    found = set(
        profiles[["donor", "from_stop", "to_stop"]].itertuples(index=False, name=None)
    )
    if required - found:
        raise ValueError(f"brak całej krawędzi: {sorted(required - found)}")
    return profiles.assign(bin_s=bin_s, fallback="observed_bin")


def lookup_profile(
    profiles: pd.DataFrame, donor: str, from_stop: str, to_stop: str, departure_s: float
) -> tuple[float, float, str]:
    """Odczytuje czas krawędzi, jawnie oznaczając zastępstwa komórki.

    Args:
        profiles: Wynik build_donor_profiles z niepustymi komórkami.
        donor: Identyfikator linii dawcy.
        from_stop: Źródłowy słupek skierowanego odcinka.
        to_stop: Docelowy słupek skierowanego odcinka.
        departure_s: Planowa pora odjazdu [s doby GTFS].

    Returns:
        Jazda [s], postój źródła [s], observed_bin/edge_median/clamped_bin.

    Raises:
        ValueError: Brak odcinka, niepoprawna pora lub niepoprawny profil.
    """
    p = profiles.loc[
        profiles.donor.eq(donor)
        & profiles.from_stop.eq(from_stop)
        & profiles.to_stop.eq(to_stop)
    ].sort_values("bin_start_s")
    if p.empty or not np.isfinite(departure_s):
        raise ValueError("brak profilu albo niepoprawna pora")
    width = int(p.bin_s.iloc[0])
    bucket = 25200 + int((departure_s - 25200) // width) * width
    hit = p.loc[p.bin_start_s.eq(bucket)]
    if not hit.empty:
        values, flag = hit.iloc[0], "observed_bin"
    elif departure_s < 25200 or departure_s >= 68400:
        values = p.iloc[0 if departure_s < 25200 else -1]
        flag = "clamped_bin"
    else:
        values, flag = p[["travel_s", "dwell_s"]].median(), "edge_median"
    travel, dwell = float(values.travel_s), float(values.dwell_s)
    if not np.isfinite([travel, dwell]).all() or min(travel, dwell) < 0:
        raise ValueError("niepoprawny profil czasu")
    return travel, dwell, flag
