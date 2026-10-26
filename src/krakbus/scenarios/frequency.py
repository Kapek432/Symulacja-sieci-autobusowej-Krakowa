"""Materializacja rozkładów i pochodzenie kursów po zmianie częstotliwości."""

import hashlib
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from krakbus.calib.leave_line_out import plan_frame
from krakbus.scenarios.protocol import FrequencyChange
from krakbus.sim.network import Network


def reindex_network(net: Network, trips: pd.DataFrame, rows: pd.DataFrame) -> Network:
    """Porządkuje kursy i zdarzenia wariantu oraz odtwarza indeksy wierszy.

    Args:
        net: Sieć dostarczająca datę, początek doby i wspólne odcinki.
        trips: Ramka kursów indeksowana trip_id z block_key i start_s.
        rows: Ramka stop_times ze zdarzeniami i czasami w sekundach.

    Returns:
        Sieć z uporządkowanymi kursami i zdarzeniami; odcinki są kopiowane bez zmian.

    Raises:
        ValueError: Kurs ma mniej niż dwa przystanki, zdarzenia się powtarzają
            lub rozkład zawiera ujemny czas jazdy albo postoju.
    """
    trips = (
        trips.reset_index()
        .sort_values(["block_key", "start_s", "trip_id"])
        .set_index("trip_id")
    )
    rows = rows.loc[rows.trip_id.isin(trips.index)].copy()
    order = pd.Series(np.arange(len(trips)), index=trips.index)
    rows = (
        rows.assign(_order=rows.trip_id.map(order))
        .sort_values(["_order", "stop_sequence"])
        .drop(columns="_order")
        .reset_index(drop=True)
    )
    trips["n_rows"] = (
        rows.groupby("trip_id").size().reindex(trips.index).fillna(0).astype(int)
    )
    if trips.n_rows.lt(2).any() or rows.duplicated(["trip_id", "stop_sequence"]).any():
        raise ValueError("niepoprawne przystanki kursu")
    if (rows.arr_s.gt(rows.dep_s) | rows.t_s.lt(0)).any():
        raise ValueError("ujemny czas odcinka/postoju")
    trips["row_start"] = np.r_[0, trips.n_rows.to_numpy().cumsum()[:-1]]
    return replace(net, trips=trips, stop_times=rows, segments=net.segments.copy())


def change_timetable(
    net: Network, change: FrequencyChange
) -> tuple[Network, pd.DataFrame]:
    """Materializuje usuwanie lub wstawianie kursów tej samej trasy.

    Kurs syntetyczny kopiuje wcześniejszy kurs i przesuwa go do połowy przerwy.
    Tryb thin zachowuje skrajne kursy grupy linii, kierunku i wzorca przystanków.

    Args:
        net: Oryginalna sieć dnia.
        change: Tryb, linie, okno startów [start_s, end_s] i częstość wyboru przerw.

    Returns:
        Para sieci wariantu i tabeli trip_id, source_trip_id, action, shift_s;
        shift_s jest przesunięciem rozkładu w sekundach.

    Raises:
        ValueError: Kolizja identyfikatora, brak kwalifikowanych zmian albo niepoprawne
            zdarzenia.
    """
    trips, rows = net.trips.copy(deep=True), net.stop_times.copy(deep=True)
    patterns = rows.groupby("trip_id", sort=False).stop_id.agg(tuple)
    chosen = trips.loc[
        trips.route_id.astype(str).isin(change.routes)
        & trips.start_s.between(change.start_s, change.end_s)
    ].copy()
    chosen["_pattern"] = patterns.reindex(chosen.index)
    lineage = [
        {"trip_id": t, "source_trip_id": t, "action": "retained", "shift_s": 0.0}
        for t in trips.index
    ]
    additions, new_rows, removed = [], [], set()
    for _, group in chosen.reset_index().groupby(
        ["route_id", "direction_id", "_pattern"], sort=True
    ):
        group = group.sort_values(["start_s", "trip_id"])
        if change.mode == "thin":
            removed.update(
                group.iloc[1:-1].iloc[change.every - 1 :: change.every].trip_id
            )
        elif change.mode == "insert":
            gaps = [
                (a, b)
                for a, b in zip(group.itertuples(), list(group.itertuples())[1:])
                if b.start_s > a.start_s
            ]
            for a, b in gaps[change.every - 1 :: change.every]:
                shift = (b.start_s - a.start_s) / 2
                token = hashlib.sha256(
                    f"{a.trip_id}|{b.trip_id}|{shift}".encode()
                ).hexdigest()[:24]
                tid = f"s3-{token}"
                if tid in trips.index or any(x.name == tid for x in additions):
                    raise ValueError("kolizja identyfikatora syntetycznego")
                trip = trips.loc[a.trip_id].copy().rename(tid)
                trip[["start_s", "end_s"]] += shift
                additions.append(trip)
                st = rows.loc[rows.trip_id.eq(a.trip_id)].copy()
                st["trip_id"] = tid
                st[["arr_s", "dep_s"]] += shift
                new_rows.append(st)
                lineage.append(
                    {
                        "trip_id": tid,
                        "source_trip_id": a.trip_id,
                        "action": "inserted",
                        "shift_s": shift,
                    }
                )
    if change.mode != "control" and not removed and not additions:
        raise ValueError("brak kwalifikowanych kursów/przerw interwencji")
    for item in lineage:
        if item["trip_id"] in removed:
            item["action"] = "removed"
    trips = trips.drop(index=list(removed))
    if additions:
        added = pd.DataFrame(additions).rename_axis("trip_id")
        trips = pd.concat([trips, added])
        rows = pd.concat([rows, *new_rows], ignore_index=True)
    return reindex_network(net, trips, rows), pd.DataFrame(lineage)


def variant_plan(net: Network) -> pd.DataFrame:
    """Tworzy plan wariantu do metryk i audytu poprzedników.

    Args:
        net: Zmaterializowana sieć wariantu.

    Returns:
        Plan zdarzeń z next_sequence, to_stop, prev_trip i layover_in_s [s].
    """
    plan = plan_frame(net)
    adjacency = net.stop_times[["trip_id", "stop_sequence"]].copy()
    group = net.stop_times.groupby("trip_id", sort=False)
    adjacency["next_sequence"] = group.stop_sequence.shift(-1)
    adjacency["to_stop"] = group.stop_id.shift(-1)
    return plan.merge(
        adjacency, on=["trip_id", "stop_sequence"], validate="one_to_one"
    ).merge(
        net.trips[["prev_trip", "layover_in_s"]],
        left_on="trip_id",
        right_index=True,
        validate="many_to_one",
    )


@dataclass(frozen=True)
class FrequencyPlan:
    """Rozkład interwencji częstotliwości wraz z audytem.

    Attributes:
        network: Sieć po zmianie kursów i przebudowie bloków.
        plan: Plan zdarzeń do obliczania metryk.
        lineage: Pochodzenie zachowanych, usuniętych i wstawionych kursów.
        audit: Przypisanie kursów do nowych bloków i poprzedników.
        resources: Miary rozkładowe linii i całego zakresu; czasy w sekundach.
    """

    network: Network
    plan: pd.DataFrame
    lineage: pd.DataFrame
    audit: pd.DataFrame
    resources: pd.DataFrame


def prepare_frequency(
    net: Network, change: FrequencyChange, scope: tuple[str, ...]
) -> FrequencyPlan:
    """Przygotowuje zmianę częstotliwości, wykonalne bloki i audyt.

    Args:
        net: Oryginalna sieć dnia.
        change: Specyfikacja zmiany kursów i minimum obrotu na pętli.
        scope: Linie zakresu, obejmujące domknięcie zmienianych bloków.

    Returns:
        FrequencyPlan z siecią, planem, pochodzeniem kursów i miarami zasobów.

    Raises:
        ValueError: Niepoprawna zmiana, niedomknięty zakres lub niewykonalny obieg.
    """
    from krakbus.scenarios.frequency_blocks import rebuild_blocks, resource_summary

    target, lineage = change_timetable(net, change)
    target, audit = rebuild_blocks(net, target, change, scope)
    return FrequencyPlan(
        target, variant_plan(target), lineage, audit, resource_summary(target, scope)
    )
