"""Siec doby obslugi: kursy wszystkich linii, przystanki, odcinki i lancuchy (bloki)."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from krakbus.ingest.gtfs_versions import gtfs_day_start
from krakbus.observed.events import ScheduleIndex


@dataclass(frozen=True)
class Network:
    """Sieć dnia obsługi w postaci uporządkowanych tablic.

    Attributes:
        service_date: Data obsługi ISO YYYY-MM-DD.
        day_start: Początek doby GTFS (lokalne południe minus 12 h), sekundy epoki.
        trips: Ramka indeksowana trip_id, uporządkowana po block_key i start_s;
            zawiera route_id, direction_id, block_key, blk_idx, start_s, end_s,
            prev_trip, layover_in_s, row_start i n_rows. Czasy i przerwy są w sekundach.
        stop_times: Ramka w kolejności kursów i stop_sequence z trip_id, stop_sequence,
            stop_id, arr_s, dep_s, t_s, seg_id. Czasy są sekundami doby GTFS; t_s
            to czas od odjazdu do następnego przyjazdu, równy 0 na końcu kursu.
            seg_id=-1 oznacza brak odcinka wychodzącego na ostatnim przystanku.
        segments: Ramka indeksowana seg_id z parą from_stop, to_stop opisującą
            skierowany odcinek; indeksy odpowiadają pierwszemu wymiarowi Noise.u.
    """

    service_date: str
    day_start: float
    trips: pd.DataFrame
    stop_times: pd.DataFrame
    segments: pd.DataFrame


def _day_trips(idx: ScheduleIndex, ymd: str) -> pd.DataFrame:
    """Wyznacza aktywne kursy i ich bezpośrednich poprzedników w blokach.

    Args:
        idx: Indeks planu i efektywnego kalendarza obsługi.
        ymd: Data obsługi w formacie YYYYMMDD.

    Returns:
        Ramka kursów uporządkowana po bloku i starcie, z prev_trip oraz przerwą
        layover_in_s [s]. Brak block_id tworzy osobny łańcuch kursu.

    Raises:
        ValueError: Brak aktywnych kursów w dniu.
    """
    services = set(idx.calendar.loc[idx.calendar["date"] == ymd, "service_id"])
    plan = idx.trip_plan[idx.trip_plan["service_id"].isin(services)].reset_index()
    if plan.empty:
        raise ValueError(f"brak aktywnych kursow w dniu {ymd}")
    # kurs bez block_id jest osobnym lancuchem
    block = plan["block_id"].astype("string").fillna(plan["trip_id"].astype("string"))
    plan["block_key"] = plan["service_id"].astype(str) + "|" + block
    plan["start_s"] = plan["start_s"].astype(float)
    plan["end_s"] = plan["end_s"].astype(float)
    t = plan.sort_values(["block_key", "start_s", "trip_id"]).reset_index(drop=True)
    g = t.groupby("block_key", sort=False)
    t["blk_idx"] = g.cumcount()
    t["prev_trip"] = g["trip_id"].shift(1)
    t["layover_in_s"] = t["start_s"] - g["end_s"].shift(1)
    cols = [
        "trip_id",
        "route_id",
        "direction_id",
        "block_key",
        "blk_idx",
        "start_s",
        "end_s",
    ]
    return t[cols + ["prev_trip", "layover_in_s"]]


def _day_stop_times(idx: ScheduleIndex, trips: pd.DataFrame) -> pd.DataFrame:
    """Porządkuje przystanki kursów i oblicza wychodzący czas przejazdu.

    Args:
        idx: Indeks rozkładu z tabelą stop_times.
        trips: Ramka wybranych kursów z kolumną trip_id, w docelowej kolejności.

    Returns:
        Ramka zdarzeń z to_stop i t_s [s], równym następny przyjazd minus obecny
        odjazd. Ostatni przystanek ma brak to_stop i czas t_s równy zero.
    """
    order = pd.Series(np.arange(len(trips)), index=trips["trip_id"])
    st = idx.stop_times[idx.stop_times["trip_id"].isin(order.index)]
    st = st.assign(_o=st["trip_id"].map(order)).sort_values(["_o", "stop_sequence"])
    st = st.drop(columns="_o").reset_index(drop=True)
    st["arr_s"] = st["arr_s"].astype(float)
    st["dep_s"] = st["dep_s"].astype(float)
    g = st.groupby("trip_id", sort=False)
    st["to_stop"] = g["stop_id"].shift(-1)
    st["t_s"] = (g["arr_s"].shift(-1) - st["dep_s"]).fillna(0.0)
    return st


def build_network(idx: ScheduleIndex, service_date: str, tz: str) -> Network:
    """Buduje sieć wszystkich aktywnych linii w dniu obsługi.

    Args:
        idx: Indeks rozkładu z index_schedule, z efektywnym kalendarzem obsługi.
        service_date: Data obsługi ISO YYYY-MM-DD.
        tz: Strefa czasowa pakietu rozkładowego GTFS, używana do początku doby.

    Returns:
        Sieć dnia z kursami, przystankami i odcinkami; zakres wybiera select_trips.

    Raises:
        ValueError: W dniu nie ma aktywnych kursów.
    """
    ymd = service_date.replace("-", "")
    trips = _day_trips(idx, ymd)
    st = _day_stop_times(idx, trips)
    has = st["to_stop"].notna()
    pairs = st.loc[has, ["stop_id", "to_stop"]].set_axis(
        ["from_stop", "to_stop"], axis=1
    )
    segments = (
        pairs.drop_duplicates()
        .sort_values(["from_stop", "to_stop"])
        .reset_index(drop=True)
    )
    seg_ix = pd.MultiIndex.from_frame(segments)
    st["seg_id"] = -1
    st.loc[has, "seg_id"] = seg_ix.get_indexer(pd.MultiIndex.from_frame(pairs))
    counts = st.groupby("trip_id", sort=False).size()
    trips["n_rows"] = trips["trip_id"].map(counts).fillna(0).astype(int)
    trips["row_start"] = np.r_[0, np.cumsum(trips["n_rows"].to_numpy())[:-1]]
    segments.index.name = "seg_id"
    day_start = float(gtfs_day_start(pd.Series([ymd]), tz).iloc[0])
    cols = ["trip_id", "stop_sequence", "stop_id", "arr_s", "dep_s", "t_s", "seg_id"]
    return Network(
        service_date, day_start, trips.set_index("trip_id"), st[cols], segments
    )


def select_trips(net: Network, routes: list[str] | None) -> np.ndarray:
    """Wybiera pozycje kursów wskazanych linii.

    Args:
        net: Sieć dnia.
        routes: Tekstowe identyfikatory linii albo None dla całej sieci.

    Returns:
        Jednowymiarowa tablica pozycji w net.trips, w kolejności sieci.
    """
    if routes is None:
        return np.arange(len(net.trips))
    return np.flatnonzero(net.trips["route_id"].astype(str).isin(routes).to_numpy())


def chain_order(net: Network, sel: np.ndarray) -> pd.DataFrame:
    """Ustala kolejność wybranych kursów i ich poprzedników w blokach.

    Args:
        net: Sieć dnia z blokami i poprzednikami kursów.
        sel: Jednowymiarowa tablica pozycji wybranych kursów w net.trips.

    Returns:
        Ramka z trip (pozycja kursu), pos (pozycja w wybranej części bloku)
        i prev_sel (pozycja bezpośredniego poprzednika w sieci lub -1 poza wyborem).
    """
    sel = np.sort(sel)
    trips = net.trips
    at = pd.Series(np.arange(len(trips)), index=trips.index)
    prev = trips["prev_trip"].map(at).to_numpy(float)[sel]
    chosen = np.zeros(len(trips), dtype=bool)
    chosen[sel] = True
    ok = ~np.isnan(prev)
    prev_sel = np.full(len(sel), -1)
    prev_sel[ok] = np.where(chosen[prev[ok].astype(int)], prev[ok].astype(int), -1)
    out = pd.DataFrame({"trip": sel, "block": trips["block_key"].to_numpy()[sel]})
    out["pos"] = out.groupby("block", sort=False).cumcount()
    out["prev_sel"] = prev_sel
    return out[["trip", "pos", "prev_sel"]]
