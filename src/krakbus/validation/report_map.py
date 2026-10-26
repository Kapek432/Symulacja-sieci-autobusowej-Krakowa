"""Mapa różnic przyrostów: osobne dni i okna, na wspólnym wsparciu."""

from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.summary import KEY
from krakbus.validation.shared import segment_increments


def map_cells(plan, observed, predictions, protocol):
    """Agreguje różnice przyrostów opóźnienia na odcinkach do komórek mapy.

    Args:
        plan: Plan GTFS z kluczem (`service_date`, `trip_id`, `stop_sequence`), czasami
            `arr_s`/`dep_s` w sekundach doby GTFS i metadanymi linii.
        observed: Obserwowane zdarzenia z kluczem (`service_date`, `trip_id`,
            `stop_sequence`) i opóźnieniami w sekundach.
        predictions: Predykcje zdarzeń z kluczem przystankowym oraz `variant`, `cohort`,
            `model_mode` i `replication`; opóźnienia w sekundach.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.

    Returns:
        Tabela dzień/linia/odcinek/okno/wariant z `observed_s`, `simulated_s` i
        `difference_s` w sekundach.

    Raises:
        ValueError: Gdy wariant lub seed traci wymagane wsparcie obserwowanych odcinków.
    """
    reference = segment_increments(plan, observed)
    candidate = pd.concat(
        [
            segment_increments(plan, values).assign(variant=variant)
            for variant, values in predictions.groupby("variant")
        ],
        ignore_index=True,
    )
    keys = pd.MultiIndex.from_frame(reference[KEY])
    for _, replica in predictions.groupby(["variant", "replication"]):
        increments = segment_increments(plan, replica)
        if not keys.isin(pd.MultiIndex.from_frame(increments[KEY])).all():
            raise ValueError("utrata wymaganego wsparcia mapy")
    candidate = candidate.merge(reference[KEY], on=KEY, validate="many_to_one")
    labels = ["service_date", "route_id", "stop_id", "to_stop", "window"]
    for frame in (reference, candidate):
        frame["window"] = (frame.dep_s // protocol.window_s).astype(int)
    obs = (
        reference.groupby(labels)
        .increment_s.agg(observed_s="mean", n="size")
        .reset_index()
    )
    daily = candidate.groupby(labels + ["variant", "replication"]).increment_s.mean()
    sim = daily.groupby(labels + ["variant"]).mean().rename("simulated_s").reset_index()
    result = sim.merge(obs, on=labels, validate="many_to_one")
    result["difference_s"] = result.simulated_s - result.observed_s
    result["cohort"] = result.service_date.map(protocol.cohort_for)
    return result


def render_maps(cells: pd.DataFrame, stops: pd.DataFrame, root: Path):
    """Zapisuje mapy różnic przyrostów opóźnienia na wspólnych odcinkach.

    Args:
        cells: Tabela ocen według przystanku i wariantu, utworzona przez map_cells.
        stops: Tabela przystanków z identyfikatorami i współrzędnymi.
        root: Katalog główny źródeł lub plików wynikowych.

    Returns:
        Lista względnych ścieżek map HTML; pusta dla pustej tabeli ocen lub przystanków.

    Raises:
        ValueError: Gdy któremuś końcowi ocenianego odcinka brakuje współrzędnych
            przystanku.
    """
    import pydeck as pdk

    if cells.empty or stops.empty:
        return []
    coords = stops.drop_duplicates("stop_id").set_index("stop_id")
    valid = cells.stop_id.isin(coords.index) & cells.to_stop.isin(coords.index)
    if not valid.all():
        raise ValueError("brak współrzędnych przystanków mapy")
    paths = []
    for (cohort, day, window, variant), group in cells.groupby(
        ["cohort", "service_date", "window", "variant"], sort=True
    ):
        frame = group.copy()
        frame["start"] = [
            [float(coords.loc[s, "stop_lon"]), float(coords.loc[s, "stop_lat"])]
            for s in frame.stop_id
        ]
        frame["end"] = [
            [float(coords.loc[s, "stop_lon"]), float(coords.loc[s, "stop_lat"])]
            for s in frame.to_stop
        ]
        # Stała skala +/-120 s pozwala porównywać kolory między dniami i wariantami.
        frame["color"] = [
            [220, int(220 * (1 - min(abs(v) / 120, 1))), 40]
            if v >= 0
            else [40, int(220 * (1 - min(abs(v) / 120, 1))), 220]
            for v in frame.difference_s
        ]
        midpoint = np.mean(frame.start.tolist(), axis=0)
        deck = pdk.Deck(
            layers=[
                pdk.Layer(
                    "LineLayer",
                    frame,
                    get_source_position="start",
                    get_target_position="end",
                    get_color="color",
                    get_width=4,
                    pickable=True,
                )
            ],
            map_provider=None,
            initial_view_state=pdk.ViewState(
                longitude=float(midpoint[0]), latitude=float(midpoint[1]), zoom=11
            ),
            tooltip={
                "text": "Linia {route_id}: {stop_id} → {to_stop}\n"
                "obs {observed_s} s, sim {simulated_s} s\n"
                "sim − obs {difference_s} s; n={n}"
            },
        )
        name = f"maps/{cohort}-{day}-w{window}-{variant}.html"
        (root / "maps").mkdir(exist_ok=True)
        deck.to_html(str(root / name), open_browser=False)
        paths.append(name)
    return paths
