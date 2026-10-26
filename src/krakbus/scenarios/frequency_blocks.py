"""Deterministyczny przydział wykonalnych obiegów i rozkładowe miary zasobów."""

import heapq

import numpy as np
import pandas as pd

from krakbus.scenarios.frequency import reindex_network
from krakbus.scenarios.protocol import FrequencyChange
from krakbus.sim.network import Network


def rebuild_blocks(
    original: Network, changed: Network, change: FrequencyChange, scope: tuple[str, ...]
) -> tuple[Network, pd.DataFrame]:
    """Zachłannie przydziela pojazdy do zmienionych kursów zgodnych terminalami.

    Wybierany jest najpóźniej gotowy pojazd na terminalu; gdy go brak,
    powstaje nowy blok. Wynik nie jest dowodem minimalnej liczby pojazdów.

    Args:
        original: Sieć określająca bloki dotknięte interwencją.
        changed: Sieć po zmianie listy kursów.
        change: Linie interwencji i minimum obrotu w sekundach.
        scope: Linie dopuszczone w symulacji.

    Returns:
        Para sieci z przebudowanymi blokami i tabeli audytu przypisań.

    Raises:
        ValueError: Zakres nie obejmuje bloków, wystąpiła kolizja nazwy lub niewykonalny
            obieg.
    """
    blocks = set(
        original.trips.loc[
            original.trips.route_id.astype(str).isin(change.routes), "block_key"
        ]
    )
    closure = original.trips.loc[original.trips.block_key.isin(blocks)]
    missing = set(closure.route_id.astype(str)) - set(scope)
    if missing:
        raise ValueError(f"rozszerz zakres o linie: {sorted(missing)}")
    trips = changed.trips.copy(deep=True)
    chosen = (
        trips.loc[trips.block_key.isin(blocks)]
        .reset_index()
        .sort_values(["start_s", "trip_id"])
    )
    groups = changed.stop_times.groupby("trip_id", sort=False)
    first, last = groups.stop_id.first(), groups.stop_id.last()
    # Maintain terminal-specific ready and busy heaps; pick latest ready first.
    busy, ready = {}, {}
    count = 0
    audit = []
    for row in chosen.itertuples():
        terminal = first.loc[row.trip_id]
        waiting = busy.setdefault(terminal, [])
        available = ready.setdefault(terminal, [])
        while waiting and waiting[0][0] <= row.start_s:
            when, block, prev = heapq.heappop(waiting)
            heapq.heappush(available, (-when, block, prev))
        if available:
            _, block, prev = heapq.heappop(available)
            gap = row.start_s - trips.loc[prev, "end_s"]
        else:
            block, prev, gap = f"s3-block-{count:06d}", None, np.nan
            count += 1
            if block in set(original.trips.block_key):
                raise ValueError("kolizja identyfikatora bloku")
        trips.loc[row.trip_id, ["block_key", "prev_trip", "layover_in_s"]] = [
            block,
            prev,
            gap,
        ]
        heapq.heappush(
            busy.setdefault(last.loc[row.trip_id], []),
            (row.end_s + change.min_turnaround_s, block, row.trip_id),
        )
        audit.append(
            {
                "trip_id": row.trip_id,
                "block_key": block,
                "prev_trip": prev,
                "layover_in_s": gap,
                "terminal": terminal,
            }
        )
    result = reindex_network(changed, trips, changed.stop_times)
    touched = result.trips.block_key.str.startswith("s3-block-")
    result.trips.loc[touched, "blk_idx"] = (
        result.trips.loc[touched].groupby("block_key").cumcount()
    )
    for row in result.trips.loc[touched].itertuples():
        if pd.notna(row.prev_trip):
            prev = result.trips.loc[row.prev_trip]
            if (
                prev.end_s + change.min_turnaround_s > row.start_s
                or last.loc[row.prev_trip] != first.loc[row.Index]
            ):
                raise ValueError("niewykonalny obieg")
    return result, pd.DataFrame(audit)


def resource_summary(net: Network, routes: tuple[str, ...]) -> pd.DataFrame:
    """Oblicza rozkładowe zasoby i odstępy dla linii oraz całego zakresu.

    Args:
        net: Sieć wariantu z przypisaniem bloków.
        routes: Linie uwzględniane osobno i łącznie jako all.

    Returns:
        Ramka scope, trips, blocks, peak_in_service, in_service_s, occupied_s,
        headway_median_s i headway_p90_s. Czasy są w sekundach; occupied_s
        obejmuje przerwy między skrajnymi kursami bloku w danym wyborze.
    """
    records = []
    patterns = net.stop_times.groupby("trip_id").stop_id.agg(tuple)
    for label, selection in [(r, (r,)) for r in routes] + [("all", routes)]:
        trips = net.trips.loc[net.trips.route_id.astype(str).isin(selection)].copy()
        trips["_pattern"] = patterns.reindex(trips.index)
        events = [(r.start_s, 1) for r in trips.itertuples()] + [
            (r.end_s, -1) for r in trips.itertuples()
        ]
        occupancy, peak = 0, 0
        for _, delta in sorted(events):
            occupancy += delta
            peak = max(peak, occupancy)
        spans = trips.groupby("block_key").agg(
            start=("start_s", "min"), end=("end_s", "max")
        )
        gaps = (
            trips.sort_values("start_s")
            .groupby(["route_id", "direction_id", "_pattern"])
            .start_s.diff()
            .dropna()
        )
        records.append(
            {
                "scope": label,
                "trips": len(trips),
                "blocks": trips.block_key.nunique(),
                "peak_in_service": peak,
                "in_service_s": float((trips.end_s - trips.start_s).sum()),
                "occupied_s": float((spans.end - spans.start).sum()),
                "headway_median_s": float(gaps.median()) if len(gaps) else np.nan,
                "headway_p90_s": float(gaps.quantile(0.9)) if len(gaps) else np.nan,
            }
        )
    return pd.DataFrame(records)
