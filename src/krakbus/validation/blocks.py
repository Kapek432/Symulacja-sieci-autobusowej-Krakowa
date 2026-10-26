"""Graf relacji linii i dobowe korelacje par połączonych wyłącznie blokami."""

from itertools import combinations

import numpy as np
import pandas as pd

from krakbus.calib.groups import route_descriptors
from krakbus.calib.summary import KEY
from krakbus.validation.protocol import Protocol

PAIR_COLUMNS = [
    "route_a",
    "route_b",
    "kind",
    "reference_a",
    "reference_b",
    "shared_segment",
    "cross_route_block",
    "status",
]


def select_pairs(
    training_networks: dict, training: pd.DataFrame, protocol: Protocol
) -> pd.DataFrame:
    """Dobiera pary linii i kontrole częstotliwości wyłącznie z sieci calib.

    Args:
        training_networks: Sieci GTFS indeksowane datą obsługi, wyłącznie dla dni calib.
        training: Zdarzenia kalibracyjne z kluczem (`service_date`, `trip_id`,
            `stop_sequence`), metadanymi planu i opóźnieniami w sekundach.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.

    Returns:
        Tabela `PAIR_COLUMNS`; brak dopuszczalnych kontroli oznacza
        `no_eligible_controls` przy parze referencyjnej.

    Raises:
        ValueError: Gdy sieci wykraczają poza dni calib albo mają niezgodną datę.
    """
    if set(training_networks) - set(protocol.calibration_days):
        raise ValueError("wybór par wymaga wyłącznie GTFS calib")
    shared, blocks = set(), set()
    descriptors = route_descriptors(training_networks)
    frequencies = (3600 / descriptors.median_headway_s).to_dict()
    for day, net in training_networks.items():
        if day != net.service_date:
            raise ValueError("niezgodna data sieci treningowej")
        frame = net.stop_times.loc[net.stop_times.seg_id.ge(0)].merge(
            net.trips[["route_id"]], left_on="trip_id", right_index=True
        )
        frame = frame.merge(net.segments, left_on="seg_id", right_index=True)
        for _, group in frame.groupby(["from_stop", "to_stop"], sort=True):
            shared.update(combinations(sorted(set(map(str, group.route_id))), 2))
        previous = net.trips.prev_trip.map(net.trips.route_id)
        for a, b in zip(previous, net.trips.route_id):
            if pd.notna(a) and str(a) != str(b):
                blocks.add(tuple(sorted((str(a), str(b)))))
    rows = []
    for a, b in sorted(shared | blocks):
        kind = (
            "shared_and_block"
            if (a, b) in shared & blocks
            else ("shared_segment" if (a, b) in shared else "block_only")
        )
        rows.append(
            {
                "route_a": a,
                "route_b": b,
                "kind": kind,
                "reference_a": a,
                "reference_b": b,
                "shared_segment": (a, b) in shared,
                "cross_route_block": (a, b) in blocks,
                "status": "ok",
            }
        )
    rng = np.random.default_rng(protocol.bootstrap_seed)
    candidates = set(combinations(sorted(frequencies), 2)) - shared - blocks
    references = [row for row in rows if row["kind"] == "block_only"]
    for reference in references:
        a, b = reference["route_a"], reference["route_b"]
        fa, fb = frequencies[a], frequencies[b]
        controls = []
        if np.isfinite([fa, fb]).all() and min(fa, fb) > 0:
            for c, d in sorted(candidates):
                for c1, d1 in ((c, d), (d, c)):
                    fc, fd = frequencies[c1], frequencies[d1]
                    tolerance = protocol.control_frequency_tolerance
                    if abs(fc / fa - 1) <= tolerance and abs(fd / fb - 1) <= tolerance:
                        controls.append((c1, d1))
                        break
        if not controls:
            reference["status"] = "no_eligible_controls"
            continue
        chosen = rng.choice(
            len(controls),
            size=min(protocol.controls_per_pair, len(controls)),
            replace=False,
        )
        for index in sorted(chosen):
            c, d = controls[index]
            rows.append(
                {
                    "route_a": c,
                    "route_b": d,
                    "kind": "control",
                    "reference_a": a,
                    "reference_b": b,
                    "shared_segment": False,
                    "cross_route_block": False,
                    "status": "ok",
                }
            )
    return pd.DataFrame(rows, columns=PAIR_COLUMNS)


def score_pairs(
    pairs: pd.DataFrame, plan: pd.DataFrame, events: pd.DataFrame, protocol: Protocol
) -> pd.DataFrame:
    """Liczy dobowe korelacje średnich opóźnień w wspólnych oknach czasu.

    Args:
        pairs: Tabela par linii z `route_a`, `route_b` i metadanymi doboru par.
        plan: Plan GTFS z kluczem (`service_date`, `trip_id`, `stop_sequence`), czasami
            `arr_s`/`dep_s` w sekundach doby GTFS i metadanymi linii.
        events: Zdarzenia z kluczem (`service_date`, `trip_id`, `stop_sequence`) i
            opóźnieniami w sekundach; `replication` rozróżnia symulacje.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.

    Returns:
        Tabela korelacji par i liczby wspólnych okien; niewystarczające lub stałe dane
        dają NaN ze statusem, brak zdarzeń daje pustą ramkę.

    Raises:
        ValueError: Gdy zdarzenia zawierają duplikaty klucza i replikacji.
    """
    selected = pairs.loc[pairs.kind.isin(["block_only", "control"])]
    if selected.empty or events.empty:
        return pd.DataFrame()
    values = events.copy()
    if "replication" not in values:
        values["replication"] = -1
    if values.duplicated(KEY + ["replication"]).any():
        raise ValueError("duplikaty zdarzeń w ocenie par")
    values = values[KEY + ["arr_delay_s", "replication"]].merge(
        plan[KEY + ["route_id", "arr_s"]], on=KEY, validate="many_to_one"
    )
    # Okna wyznacza plan GTFS, aby opóźnienie nie przenosiło zdarzeń między oknami.
    values["window"] = (values.arr_s // protocol.window_s).astype(int)
    cells = values.groupby(
        ["service_date", "replication", "window", "route_id"]
    ).arr_delay_s.mean()
    cells = cells.unstack("route_id")
    rows = []
    for (day, seed), group in cells.groupby(
        level=["service_date", "replication"], sort=True
    ):
        for pair in selected.itertuples(index=False):
            joined = group.reindex(columns=[pair.route_a, pair.route_b]).dropna()
            n = len(joined)
            if n < protocol.block_min_windows:
                status, correlation = "insufficient_windows", np.nan
            elif joined.iloc[:, 0].std() == 0 or joined.iloc[:, 1].std() == 0:
                status, correlation = "constant", np.nan
            else:
                status, correlation = (
                    "ok",
                    float(joined.iloc[:, 0].corr(joined.iloc[:, 1])),
                )
            rows.append(
                {
                    "service_date": day,
                    "replication": seed,
                    "route_a": pair.route_a,
                    "route_b": pair.route_b,
                    "kind": pair.kind,
                    "reference_a": pair.reference_a,
                    "reference_b": pair.reference_b,
                    "correlation": correlation,
                    "n_windows": n,
                    "status": status,
                }
            )
    return pd.DataFrame(rows)
