"""Zdarzenia przystankowe (przyjazd, odjazd, opoznienie) z raportow VehiclePositions o statusie 1."""

from dataclasses import dataclass

import pandas as pd

from krakbus.config import EventsConfig
from krakbus.ingest.gtfs_versions import Schedule, assign_service_date
from krakbus.observed.wrong_day import classify_delays, remap_wrong_day

STOPPED_AT = 1


@dataclass(frozen=True)
class ScheduleIndex:
    """Rozklad przygotowany do laczenia ze zdarzeniami.

    Attributes:
        stop_times: `trip_id`, `stop_sequence` (int), `stop_id`, `arr_s`, `dep_s`
            (sekundy doby GTFS).
        trips: `trip_id`, `route_id`, `service_id`, `gtfs_stamp`.
        bounds: indeks `trip_id`, kolumny `first_seq`, `last_seq`.
        calendar: aktywne pary (`service_id`, `date`) z efektywnego kalendarza.
        trip_plan: indeks `trip_id`; `route_id`, `direction_id`, `service_id`,
            `block_id`,
            `start_s` (odjazd z pierwszego przystanku), `end_s` (przyjazd na ostatni),
            `blk_idx` (numer kursu w bloku od 0), `block_next_trip` (nastepny kurs
            bloku).
    """

    stop_times: pd.DataFrame
    trips: pd.DataFrame
    bounds: pd.DataFrame
    calendar: pd.DataFrame
    trip_plan: pd.DataFrame


def hms(col: pd.Series) -> pd.Series:
    """Zamienia `HH:MM:SS` (godziny moga przekraczac 24) na sekundy; brak daje `<NA>` (Int64).

    Args:
        col: Seria tekstowych czasów GTFS `HH:MM:SS`, także z godziną >= 24.

    Returns:
        Seria czasów w sekundach doby GTFS z zachowaniem brakujących wartości.
    """
    p = col.astype("string").str.strip().str.split(":", expand=True)
    return pd.to_numeric(p[0]) * 3600 + pd.to_numeric(p[1]) * 60 + pd.to_numeric(p[2])


def index_schedule(sched: Schedule) -> ScheduleIndex:
    """Liczy raz kolumny rozkladu potrzebne przy kazdym dniu.

    Args:
        sched: Połączony rozkład GTFS z kalendarzem i czasami przystankowymi.

    Returns:
        Indeks zawierający czasy w sekundach GTFS, granice kursów, kalendarz i kolejność
        bloków.
    """
    st = sched.stop_times.copy()
    st["stop_sequence"] = st["stop_sequence"].astype(int)
    st["arr_s"] = hms(st["arrival_time"])
    st["dep_s"] = hms(st["departure_time"])
    bounds = st.groupby("trip_id")["stop_sequence"].agg(first_seq="min", last_seq="max")
    return ScheduleIndex(
        stop_times=st[["trip_id", "stop_sequence", "stop_id", "arr_s", "dep_s"]],
        trips=sched.trips[["trip_id", "route_id", "service_id", "gtfs_stamp"]],
        bounds=bounds,
        calendar=sched.calendar,
        trip_plan=plan_blocks(sched.trips, st),
    )


def plan_blocks(trips: pd.DataFrame, st: pd.DataFrame) -> pd.DataFrame:
    """Rozkladowe czasy kursow i kolejnosc w bloku (`service_id`, `block_id`).

    Args:
        trips: Tabela kursów GTFS z `trip_id`, `service_id`, `block_id`, linią i
            kierunkiem.
        st: Czasy przystankowe z `trip_id`, `stop_sequence`, `arr_s` i `dep_s` w
            sekundach doby GTFS.

    Returns:
        Ramka indeksowana `trip_id`, z `start_s`, `end_s`, `blk_idx` i
        `block_next_trip`; brak bloku pozostawia brak kolejności.
    """
    st = st.sort_values(["trip_id", "stop_sequence"])
    g = st.groupby("trip_id")
    times = pd.DataFrame({"start_s": g["dep_s"].first(), "end_s": g["arr_s"].last()})
    cols = ["trip_id", "route_id", "direction_id", "service_id", "block_id"]
    plan = trips[cols].drop_duplicates("trip_id").join(times, on="trip_id")
    plan = plan.sort_values(["service_id", "block_id", "start_s", "trip_id"])
    blk = plan.dropna(subset=["block_id"]).groupby(["service_id", "block_id"])
    plan["blk_idx"] = blk.cumcount().astype("Int64")
    plan["block_next_trip"] = blk["trip_id"].shift(-1)
    return plan.set_index("trip_id")


def clean_positions(vp: pd.DataFrame) -> pd.DataFrame:
    """Odrzuca niepelne raporty i powtorzenia, sortuje po pojezdzie i czasie, dodaje sasiednie raporty.

    `prev_ts`/`next_ts` to czasy poprzedniego i nastepnego raportu pojazdu; odstep do
    nich jest
    niepewnoscia momentu przyjazdu i odjazdu.

    Args:
        vp: Raporty VehiclePositions z `VP_COLS`; `veh_ts` i `fetched_at` w sekundach
            epoki UTC.

    Returns:
        Raporty bez niepełnych rekordów i duplikatów pojazd/czas; `prev_ts` i `next_ts`
        są brakujące na krawędziach obserwacji.
    """
    vp = vp.dropna(
        subset=["veh_ts", "trip_id", "current_stop_sequence", "current_status"]
    )
    vp = vp.astype(
        {"veh_ts": "int64", "current_stop_sequence": "int64", "current_status": "int64"}
    )
    vp["vehicle_id"] = vp["vehicle_id"].astype(str)
    vp["trip_id"] = vp["trip_id"].astype(str)
    vp = (
        vp.drop_duplicates(["vehicle_id", "veh_ts"])
        .sort_values(["vehicle_id", "veh_ts"])
        .copy()
    )
    vp["prev_ts"] = vp.groupby("vehicle_id")["veh_ts"].shift(1)
    vp["next_ts"] = vp.groupby("vehicle_id")["veh_ts"].shift(-1)
    return vp


def stop_episodes(vp: pd.DataFrame, episode_gap_s: int) -> pd.DataFrame:
    """Sklada kolejne raporty statusu 1 na tym samym przystanku kursu w jeden postoj.

    Przyjazd to pierwszy raport epizodu, odjazd ostatni (dolne ograniczenie prawdziwego
    odjazdu). Wymaga raportów po `clean_positions` z kolumnami `prev_ts` i `next_ts`.

    Args:
        vp: Raporty VehiclePositions z `VP_COLS`; `veh_ts` i `fetched_at` w sekundach
            epoki UTC.
        episode_gap_s: Maksymalny odstęp raportów jednego postoju w sekundach.

    Returns:
        Epizody z czasami `arr_ts`/`dep_ts` i niepewnościami `arr_unc`/`dep_unc` w
        sekundach; nieobserwowana granica ma NaN.
    """
    s1 = (
        vp[vp["current_status"] == STOPPED_AT]
        .sort_values(["vehicle_id", "trip_id", "current_stop_sequence", "veh_ts"])
        .copy()
    )
    key = ["vehicle_id", "trip_id", "current_stop_sequence"]
    # Dłuższa luka rozdziela powroty do tego samego przystanku zamiast sklejać osobne postoje.
    gap = s1.groupby(key)["veh_ts"].diff()
    s1["ep"] = (gap.isna() | (gap > episode_gap_s)).cumsum()
    ev = (
        s1.groupby("ep")
        .agg(
            vehicle_id=("vehicle_id", "first"),
            trip_id=("trip_id", "first"),
            stop_sequence=("current_stop_sequence", "first"),
            arr_ts=("veh_ts", "min"),
            dep_ts=("veh_ts", "max"),
            n=("veh_ts", "size"),
            lat=("lat", "first"),
            lon=("lon", "first"),
        )
        .reset_index(drop=True)
    )
    ev = ev.merge(
        vp[["vehicle_id", "veh_ts", "prev_ts"]].rename(columns={"veh_ts": "arr_ts"}),
        on=["vehicle_id", "arr_ts"],
        how="left",
    )
    ev = ev.merge(
        vp[["vehicle_id", "veh_ts", "next_ts"]].rename(columns={"veh_ts": "dep_ts"}),
        on=["vehicle_id", "dep_ts"],
        how="left",
    )
    # NaN = przyjazd albo odjazd na krawedzi obserwacji pojazdu
    ev["arr_unc"] = ev["arr_ts"] - ev["prev_ts"]
    ev["dep_unc"] = ev["next_ts"] - ev["dep_ts"]
    return ev


def attach_schedule(
    ev: pd.DataFrame, idx: ScheduleIndex, cfg: EventsConfig, tz: str
) -> pd.DataFrame:
    """Dolacza rozklad, przypisuje date obslugi i liczy opoznienia oraz flagi jakosci.

    Args:
        ev: Zdarzenia przystankowe z identyfikatorami kursu i pojazdu oraz czasami epoki
            i opóźnieniami w sekundach.
        idx: Indeks rozkładu przygotowany przez `index_schedule`.
        cfg: Konfiguracja progów i ścieżek przetwarzania.
        tz: Nazwa strefy czasowej rozkładu, np. `Europe/Warsaw`.

    Returns:
        Zdarzenia z datą obsługi, planem i opóźnieniami w sekundach; niedopasowany kurs
        pozostaje z brakującymi danymi planu.
    """
    ev = ev.merge(idx.stop_times, on=["trip_id", "stop_sequence"], how="left")
    ev = ev.merge(idx.trips, on="trip_id", how="left")
    ev = ev.join(idx.bounds, on="trip_id")
    ev["is_first"] = ev["stop_sequence"] == ev["first_seq"]
    ev["is_last"] = ev["stop_sequence"] == ev["last_seq"]
    ev["service_date"], mid = assign_service_date(
        ev["arr_ts"], ev["arr_s"], ev["service_id"], idx.calendar, tz
    )
    # mid to początek doby GTFS; czas planowy >=24 h nadal należy do tej samej daty obsługi.
    ev["arr_delay_s"] = ev["arr_ts"] - (mid + ev["arr_s"])
    ev["dep_delay_s"] = ev["dep_ts"] - (mid + ev["dep_s"])
    # na pierwszym przystanku "przyjazd" to zwykle podstawienie pojazdu, nie przyjazd z trasy
    ev["arr_ok"] = (ev["arr_unc"] <= cfg.unc_ok_s) & ~ev["is_first"]
    ev["dep_ok"] = ev["dep_unc"] <= cfg.unc_ok_s
    return ev


def build_events(
    vp: pd.DataFrame, idx: ScheduleIndex, cfg: EventsConfig, tz: str
) -> pd.DataFrame:
    """Zdarzenia przystankowe ze wszystkich raportow `vp` (dowolnego okna czasu).

    Args:
        vp: surowe VehiclePositions (kolumny `krakbus.ingest.raw.VP_COLS`).
        idx: rozklad z `index_schedule`.
        cfg: progi epizodow i niepewnosci.
        tz: strefa czasowa feedu.

    Returns:
        Jeden wiersz na postoj pojazdu na przystanku, z data obslugi i opoznieniami.
    """
    ev = stop_episodes(clean_positions(vp), cfg.episode_gap_s)
    ev = attach_schedule(ev, idx, cfg, tz)
    ev = remap_wrong_day(ev, idx, cfg, tz)
    return classify_delays(ev, cfg)


def build_day(
    vp_window: pd.DataFrame, idx: ScheduleIndex, day: str, cfg: EventsConfig, tz: str
) -> pd.DataFrame:
    """Zdarzenia z data obslugi `day`, liczone z okna partycji D-1..D+1.

    Args:
        vp_window: surowe VehiclePositions z partycji UTC `day`-1, `day`, `day`+1.
        idx: rozklad z `index_schedule`.
        day: data obslugi YYYY-MM-DD.
        cfg: progi epizodow i niepewnosci.
        tz: strefa czasowa feedu.

    Returns:
        Zdarzenia dnia posortowane po pojezdzie i czasie przyjazdu.
    """
    if vp_window.empty:
        return pd.DataFrame()
    ev = build_events(vp_window, idx, cfg, tz)
    ev = ev[ev["service_date"] == day]
    return ev.sort_values(["vehicle_id", "arr_ts", "stop_sequence"]).reset_index(
        drop=True
    )
