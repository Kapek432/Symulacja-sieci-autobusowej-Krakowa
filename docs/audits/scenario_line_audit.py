"""Audyt gotowości linii M5 bez losowań, fitów ani efektów interwencji.

Uruchomienie: uv run docs/audits/scenario_line_audit.py --output KATALOG.
"""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import load_network, sha256, verify_snapshot
from krakbus.calib.summary import normalize
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.scenarios.inputs import load_scenario_inputs
from krakbus.scenarios.protocol import load_protocol

LOG = logging.getLogger(__name__)
START, END = 18000, 82800
LEGACY = ROOT / "data/processed/calib/m3-a-corridor-v2"
EVALUATION = ROOT / "data/processed/validation/m4-evaluation-inputs-v1"
REGISTRY = ROOT / "data/processed/validation/m4-scaleout-v2/registries/batch-017"
NEW_TRAIN = (
    ROOT
    / "data/processed/recalibration179-20261027/calib/179-chronological-20261027-v1"
)
NEW_VALID = ROOT / "data/processed/recalibration179-20261027/validation"


def inspect_day(snapshot, day, cohort, calibrated, loop_minima):
    """Wyznacza opisowe miary dnia oraz skierowane przejścia między liniami.

    Args:
        snapshot: Zweryfikowany katalog sieci i surowych zdarzeń.
        day: Data obsługi ISO.
        cohort: Nazwa źródła i roli dnia, bez zmiany zamrożonego splitu.
        calibrated: Zbiór linii z indywidualnym modelem w historycznym rejestrze.
        loop_minima: Linia -> minimum obrotu [s] historycznego modelu.

    Returns:
        Krotka tabel: linia/dzień, przejścia między liniami, kierunki/dzień.
        Pokrycie ma mianownik wszystkich planowych wizyt; czasy są w sekundach.
    """
    net = load_network(snapshot, day)
    trips = net.trips.copy()
    trips.index = trips.index.astype(str)
    trips["route_id"] = trips.route_id.astype(str)
    trips["direction_id"] = trips.direction_id.astype(str)
    plan = plan_frame(net)
    raw = pd.read_parquet(snapshot / f"raw/events/{day}.parquet")
    observed, _ = normalize(raw, "obs")
    keys = ["service_date", "trip_id", "stop_sequence"]
    assert not plan.duplicated(keys).any()
    assert not observed.duplicated(keys).any()
    assert not len(
        observed.merge(plan[keys], on=keys, how="left", indicator=True).query(
            '_merge == "left_only"'
        )
    )
    frame = plan.merge(
        observed[keys + ["arr_delay_s"]], on=keys, how="left", validate="one_to_one"
    )
    good = frame.arr_delay_s.notna()
    prev_route = trips.prev_trip.map(trips.route_id)
    cross = prev_route.notna() & prev_route.ne(trips.route_id)
    cuts = (
        trips.route_id.isin(calibrated)
        & prev_route.notna()
        & ~prev_route.isin(calibrated)
    )
    transitions = pd.DataFrame(
        {"from_route": prev_route[cross], "to_route": trips.loc[cross, "route_id"]}
    )
    transitions = (
        transitions.groupby(["from_route", "to_route"])
        .size()
        .rename("transitions")
        .reset_index()
    )
    transitions["service_date"], transitions["cohort"] = day, cohort
    # Odstęp na początku dominującego pełnego wzorca w każdym kierunku.
    patterns = (
        net.stop_times.sort_values(["trip_id", "stop_sequence"])
        .groupby("trip_id")
        .stop_id.agg(lambda s: "|".join(s.astype(str)))
    )
    trips["pattern"] = patterns
    selected = trips.loc[trips.start_s.ge(START) & trips.start_s.lt(END)]
    dirs = []
    for (route, direction), group in selected.groupby(["route_id", "direction_id"]):
        counts = group.pattern.value_counts()
        dominant = min(counts.index[counts.eq(counts.max())])
        times = group.loc[group.pattern.eq(dominant), "start_s"].sort_values()
        gaps = times.diff().dropna()
        rows = frame.loc[frame.trip_id.isin(group.index)]
        dirs.append(
            {
                "cohort": cohort,
                "service_date": day,
                "route_id": route,
                "direction_id": direction,
                "courses_window": len(group),
                "dominant_courses": len(times),
                "dominant_share": len(times) / len(group),
                "headway_median_s": gaps.loc[gaps.gt(0)].median(),
                "headway_ties": int(gaps.eq(0).sum()),
                "good_arrivals": int(rows.arr_delay_s.notna().sum()),
                "planned_visits": len(rows),
            }
        )
    directions = pd.DataFrame(dirs)
    # To granica strukturalnej osiągalności w czasie, bez symulacji efektu.
    reach_full, reach_subset, downstream = {}, {}, {}
    for _, block in trips.sort_values("blk_idx").groupby("block_key"):
        full_routes, subset_routes = set(), set()
        for remaining, (tid, trip) in enumerate(block.iloc[::-1].iterrows()):
            route = str(trip.route_id)
            reach_full[tid] = len(full_routes - {route})
            reach_subset[tid] = (
                len(subset_routes - {route}) if route in calibrated else 0
            )
            downstream[tid] = remaining
            full_routes.add(route)
            if route in calibrated:
                subset_routes.add(route)
            else:
                # Usunięty kurs przecina propagację w wybranym podzbiorze.
                subset_routes.clear()
    records = []
    for route, group in trips.groupby("route_id"):
        rows = frame.loc[frame.route_id.astype(str).eq(route)]
        lays = group.layover_in_s.dropna()
        d = directions.loc[directions.route_id.eq(route)]
        records.append(
            {
                "cohort": cohort,
                "service_date": day,
                "route_id": route,
                "courses": len(group),
                "courses_window": int(d.courses_window.sum()),
                "directions_window": len(d),
                "direction_min_good": int(d.good_arrivals.min()) if len(d) else 0,
                "planned_visits": len(rows),
                "good_arrivals": int(rows.arr_delay_s.notna().sum()),
                "arrival_coverage": rows.arr_delay_s.notna().mean(),
                "headway_median_s": d.headway_median_s.median(),
                "dominant_share_min": d.dominant_share.min(),
                "patterns": group.pattern.nunique(),
                "duration_median_s": (group.end_s - group.start_s).median(),
                "stops_median": group.n_rows.median(),
                "layover_median_s": lays.median(),
                "layovers": len(lays),
                "layover_below_model_fraction": (
                    lays < loop_minima.get(route, 0)
                ).mean(),
                "reachable_other_routes_full_max": max(
                    reach_full[t] for t in group.index
                ),
                "reachable_other_routes_27_max": max(
                    reach_subset[t] for t in group.index
                ),
                "downstream_courses_full_max": max(downstream[t] for t in group.index),
                "cross_in": int(cross.loc[group.index].sum()),
                "external_predecessors_27": int(cuts.loc[group.index].sum()),
                "within_27_predecessors": int(
                    (group.prev_trip.map(trips.route_id).isin(calibrated)).sum()
                ),
                "cross_out": int((prev_route.eq(route) & cross).sum()),
            }
        )
    LOG.info(
        "%s %s: %s linii, %s przyjazdów", cohort, day, len(records), int(good.sum())
    )
    return pd.DataFrame(records), transitions, directions


def main():
    """Zapisuje audyt źródeł, pokrycia, rozkładu i parametrów do nowego katalogu.

    Raises:
        ValueError: Niezgodność SHA migawki lub pochodzenia rejestru.
        AssertionError: Niespójne klucze, daty lub kontrolne sumy tabel audytu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    sources = {}
    manifests = {}
    for name, path in [
        ("legacy_training", LEGACY),
        ("legacy_evaluation", EVALUATION),
        ("registry", REGISTRY),
        ("new_training", NEW_TRAIN),
        ("new_evaluation", NEW_VALID),
    ]:
        manifests[name] = verify_snapshot(path)
        sources[name] = {
            "path": str(path.relative_to(ROOT)),
            "sha256": sha256(path / "snapshot.json"),
            "files": len(manifests[name]["files"]),
        }
    registry = ModelRegistry.load(REGISTRY)
    calibrated = {p.stem for p in (REGISTRY / "routes").glob("*.yaml")}
    assert calibrated == set(manifests["registry"]["metadata"]["accepted_routes"])
    # Produkcyjny loader sprawdza kalibracyjną tożsamość, bank i LOO; bez symulacji.
    protocol = load_protocol(
        ROOT / "configs/scenarios/disruption-network27.yaml", DEFAULT_CONFIG
    )
    historical = load_scenario_inputs(protocol, DEFAULT_CONFIG)
    sources["scenario_loader"] = {
        "verified": True,
        "origins": historical.origins,
        "fingerprints": historical.fingerprints,
    }
    settings = {
        "window_s": [START, END],
        "legacy_calib": historical.source.split["calib"],
        "legacy_valid": historical.source.split["valid"],
        "new_split": {
            k: manifests["new_training"]["metadata"]["split"][k]
            for k in ["calib", "valid"]
        },
        "selection": "opisowe cechy i wsparcie; bez odczytu efektów scenariuszy; >=30 dobrych przyjazdów/kierunek/dzień jest heurystyką audytu, nie testem jakości modelu",
    }
    coverage_path = REGISTRY.parents[1] / "coverage.csv"
    coverage = pd.read_csv(coverage_path, dtype={"route_id": str})
    all_cfg, _ = registry.resolve(coverage.route_id)
    loop_minima = {
        route: local.loop.l_min_s for route, local in all_cfg.model.routes.items()
    }
    sources["coverage"] = {
        "path": str(coverage_path.relative_to(ROOT)),
        "sha256": sha256(coverage_path),
    }
    daily, transitions, directions = [], [], []
    for label, snapshot, days in [
        ("legacy_calib", LEGACY, settings["legacy_calib"]),
        ("legacy_valid", EVALUATION, settings["legacy_valid"]),
        ("new_calib", NEW_TRAIN, settings["new_split"]["calib"]),
        ("new_valid", NEW_VALID, settings["new_split"]["valid"]),
    ]:
        for day in days:
            a, b, c = inspect_day(snapshot, day, label, calibrated, loop_minima)
            daily.append(a)
            transitions.append(b)
            directions.append(c)
    daily = pd.concat(daily, ignore_index=True)
    trans = pd.concat(transitions, ignore_index=True)
    dirs = pd.concat(directions, ignore_index=True)
    records = []
    all_routes = sorted(set(daily.route_id) | calibrated)
    for route in all_routes:
        old = daily.loc[daily.route_id.eq(route) & daily.cohort.eq("legacy_valid")]
        train = daily.loc[daily.route_id.eq(route) & daily.cohort.eq("legacy_calib")]
        new = daily.loc[daily.route_id.eq(route) & daily.cohort.eq("new_valid")]
        cfg, origins = registry.resolve([route])
        local = cfg.model.routes[route]
        connected = trans.loc[
            (trans.from_route.eq(route) | trans.to_route.eq(route))
            & trans.cohort.eq("legacy_valid")
        ]
        inside = connected.loc[
            connected.from_route.isin(calibrated) & connected.to_route.isin(calibrated)
        ]
        params = REGISTRY / "routes" / f"{route}.yaml"
        if params.exists():
            raw = yaml.safe_load(params.read_text())
            assert raw["provenance"]["model_hashes"] == registry.hashes
        records.append(
            {
                "route_id": route,
                "model_origin": origins[route],
                "route_model_sha": sha256(params) if params.exists() else "",
                "legacy_valid_days": len(old),
                "new_valid_days": len(new),
                "min_good_calib": int(train.good_arrivals.min()) if len(train) else 0,
                "min_good_valid": int(old.good_arrivals.min()) if len(old) else 0,
                "min_arrival_coverage": old.arrival_coverage.min(),
                "new_min_arrival_coverage": new.arrival_coverage.min(),
                "courses_day_mean": old.courses.mean(),
                "courses_window_day_mean": old.courses_window.mean(),
                "headway_median_s": old.headway_median_s.median(),
                "min_directions_window": old.directions_window.min(),
                "min_direction_good": old.direction_min_good.min(),
                "dominant_share_min": old.dominant_share_min.min(),
                "duration_median_s": old.duration_median_s.median(),
                "stops_median": old.stops_median.median(),
                "layover_median_s": old.layover_median_s.median(),
                "cross_in": int(old.cross_in.sum()),
                "layover_below_model_fraction_mean": old.layover_below_model_fraction.mean(),
                "reachable_other_routes_full_max": old.reachable_other_routes_full_max.max(),
                "reachable_other_routes_27_max": old.reachable_other_routes_27_max.max(),
                "downstream_courses_full_max": old.downstream_courses_full_max.max(),
                "cross_out": int(old.cross_out.sum()),
                "cross_transitions_inside27": int(inside.transitions.sum()),
                "external_predecessors27": int(old.external_predecessors_27.sum()),
                "eta_df": local.eta.df,
                "eta_scale_s": local.eta.scale_s,
                "loop_min_s": local.loop.l_min_s,
                "min_travel_s": cfg.model.min_travel_s,
                "gamma": cfg.model.gamma,
                "model_drift_min": min(local.drift_s_per_min.values()),
                "u_spatial": cfg.model.u.spatial,
            }
        )
    summary = pd.DataFrame(records)
    summary["support_screen"] = (
        summary.model_origin.eq("route")
        & summary.legacy_valid_days.eq(len(settings["legacy_valid"]))
        & summary.min_directions_window.ge(2)
        & summary.min_direction_good.ge(30)
    )
    expected = coverage.set_index("route_id").n_good.sort_index()
    measured = (
        daily.loc[daily.cohort.eq("legacy_calib")]
        .groupby("route_id")
        .good_arrivals.sum()
        .reindex(expected.index, fill_value=0)
    )
    # Pokrycie M4 używa dokładnie tych samych dobrych przyjazdów calib.
    assert measured.equals(expected.astype(measured.dtype)), (
        (measured - expected).loc[measured.ne(expected)].to_dict()
    )
    summary.to_csv(output / "route-summary.csv", index=False)
    daily.to_csv(output / "route-days.csv", index=False)
    dirs.to_csv(output / "direction-days.csv", index=False)
    trans.to_csv(output / "cross-route-transitions.csv", index=False)
    sources["new_evaluation"]["declared_routes"] = manifests["new_evaluation"][
        "metadata"
    ]["routes"]
    (output / "sources.json").write_text(
        json.dumps(
            {
                "sources": sources,
                "settings": settings,
                "script_sha256": sha256(Path(__file__)),
                "note": "Migawki nowego 179 zawierają pełne sieci i raw, lecz deklarują modelowy zakres tylko179. To audyt dostępności, nie poszerzenie kontraktu ani kalibracja pozostałych linii.",
            },
            indent=2,
        )
        + "\n"
    )
    assert not summary.route_id.duplicated().any()
    assert not daily.duplicated(["cohort", "service_date", "route_id"]).any()
    assert daily.good_arrivals.le(daily.planned_visits).all()
    assert daily.arrival_coverage.between(0, 1).all()
    LOG.info(
        "Gotowe: %s linii, %s z modelem lokalnym, %s przechodzi ekran wsparcia",
        len(summary),
        len(calibrated),
        int(summary.support_screen.sum()),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
