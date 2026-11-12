"""Zweryfikowane źródła skanu M5 z zapisanych sieci oceny."""

from dataclasses import replace
from pathlib import Path

import yaml

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.validation.inputs import load_inputs
from krakbus.validation.protocol import load_protocol


def load_design(path):
    """Wczytuje i sprawdza zamrożony projekt siatki #33.

    Args:
        path: YAML projektu, nie konfiguracja dotychczasowego run-scenarios.

    Returns:
        Słownik parametrów projektu, dopuszczający osobne smoke N=1.

    Raises:
        ValueError: Nieobsługiwane założenia lub niepoprawna siatka.
    """
    raw = yaml.safe_load(Path(path).read_text())
    if raw["schema"] != "m5-threshold-design-v1" or raw["engine"] != "fast":
        raise ValueError("nieobsługiwany projekt skanu")
    model = raw["model"]
    scheduled = model.get("revision") == "scheduled-start-v2"
    valid = (
        model.get("min_travel_s") == 1.0 and model.get("not_before_schedule") is True
        if scheduled
        else model.get("revision") is None and model.get("min_travel_s") is None
    )
    if model["gamma"] != 0 or not valid:
        raise ValueError("zmieniony kontekst modelu historycznego")
    for key, required in [("layover_factors", 1), ("shock_delays_s", 0)]:
        values = raw[key]
        if (
            not values
            or len(set(values)) != len(values)
            or required not in values
            or any(
                not isinstance(v, (int, float)) or not 0 <= v < float("inf")
                for v in values
            )
        ):
            raise ValueError("niepoprawna siatka")
    if raw["replications"] < 1 or (
        raw["replications"] < 30 and not raw.get("smoke", False)
    ):
        raise ValueError("N<30 wymaga jawnego smoke")
    if not raw["days"] or len(set(raw["days"])) != len(raw["days"]):
        raise ValueError("niepoprawne dni")
    if not raw["scopes"] or set(raw["scopes"]) - {"city_active_per_day", "network27"}:
        raise ValueError("niepoprawny zakres")
    if (
        raw["window_s"][1] <= raw["window_s"][0]
        or raw["metric_horizon_s"][1] <= raw["metric_horizon_s"][0]
    ):
        raise ValueError("niepoprawny horyzont")
    return raw


def _check_model_context(raw, model):
    """Odróżnia historyczne wejścia od jawnie przeliczanych scenariuszy."""
    spec = raw["model"]
    revision = spec.get("revision")
    valid = model.gamma == 0 and model.u.spatial == "independent"
    if revision == "scheduled-start-v2":
        valid &= (
            spec.get("min_travel_s") == 1.0
            and spec.get("not_before_schedule") is True
            and model.min_travel_s == 1.0
            and model.not_before_schedule is True
        )
    else:
        valid &= (
            revision is None
            and model.min_travel_s is None
            and model.not_before_schedule is False
        )
    if not valid:
        raise ValueError("niezgodny kontekst modelu")


def prepare_inputs(raw):
    """Sprawdza źródła, pochodzenie modeli i aktywność bez przebudowy GTFS.

    Args:
        raw: Zwalidowany projekt z literałami SHA trzech migawek.

    Returns:
        Produkcyjne wejścia M4, konfiguracja wszystkich aktywnych linii, ich
        pochodzenie oraz stały podzbiór linii z lokalnym modelem.

    Raises:
        ValueError: Zmienione źródła, niezgodny split, brak sieci oceny lub model.
    """
    roots, records = {}, {}
    for key in ["training", "evaluation", "registry"]:
        spec = raw["model"][key]
        roots[key] = ROOT / spec["path"]
        records[key] = verify_snapshot(roots[key])
        if sha256(roots[key] / "snapshot.json") != spec["sha256"]:
            raise ValueError("niezgodny SHA źródła skanu")
    train, evaluation = (
        records["training"]["metadata"],
        records["evaluation"]["metadata"],
    )
    if (
        train["split"]["calib"] != evaluation["split"]["calib"]
        or train["split"]["valid"] != evaluation["split"]["valid"]
    ):
        raise ValueError("niezgodny split")
    if set(raw["days"]) - set(evaluation["split"]["valid"]) or set(raw["days"]) - set(
        evaluation["networks"]
    ):
        raise ValueError("brak zamrożonych sieci oceny")
    # Pełna lista obejmuje także linie nieaktywne w jednym z dni; nie usuwamy dni.
    from krakbus.calib.snapshot import load_network

    routes = tuple(
        sorted(
            {
                str(r)
                for day in raw["days"]
                for r in load_network(roots["evaluation"], day).trips.route_id.unique()
            }
        )
    )
    protocol = replace(
        load_protocol(DEFAULT_CONFIG),
        routes=routes,
        cohorts=(("valid", tuple(raw["days"])),),
        calibration_days=tuple(train["split"]["calib"]),
        model_mode="post_route_fit",
        variants=("m3",),
    )
    inputs = load_inputs(roots["evaluation"], roots["registry"], protocol)
    if inputs.fingerprints.get("gtfs"):
        raise ValueError("skan nie może odbudowywać GTFS")
    cfg, origins = inputs.registry.resolve(routes)
    _check_model_context(raw, cfg.model)
    accepted = tuple(sorted(records["registry"]["metadata"]["accepted_routes"]))
    return inputs, cfg, origins, accepted


def scope_routes(raw, scope, active, accepted):
    """Zachowuje zamrożony podzbiór linii mimo rozszerzenia rejestru.

    Args:
        raw: Projekt z opcjonalną listą network_routes niezależną od liczby fitów.
        scope: city_active_per_day albo network27.
        active: Linie aktywne w rozkładzie ocenianej doby.
        accepted: Linie z indywidualnym modelem, domyślny historyczny podzbiór.

    Returns:
        Posortowana lista aktywnych linii wybranego zakresu.
    """
    active = set(map(str, active))
    if scope == "city_active_per_day":
        return sorted(active)
    return sorted(active & set(map(str, raw.get("network_routes", accepted))))


def scenario_reference(raw, key, legacy_path, legacy_sha):
    """Sprawdza jawnie przypiętą referencję nowego lub historycznego skanu.

    Args:
        raw: Projekt z references: nazwa -> path/sha256 dla nowych przeliczeń.
        key: Nazwa wymaganej referencji, np. c3 lub c4.
        legacy_path: Domyślny katalog niezmiennego historycznego artefaktu.
        legacy_sha: Oczekiwany SHA historycznego run.json.

    Returns:
        Para katalog referencji i zgodny SHA pliku run.json.

    Raises:
        ValueError: Nowy projekt nie wskazał referencji lub jej SHA jest inny.
    """
    spec = raw.get("references", {}).get(key)
    if spec is None:
        if raw["model"].get("revision") == "scheduled-start-v2":
            raise ValueError("nowy skan wymaga jawnej referencji " + key)
        path, expected = Path(legacy_path), legacy_sha
    else:
        path, expected = ROOT / spec["path"], spec["sha256"]
    if sha256(path / "run.json") != expected:
        raise ValueError("zmieniona referencja " + key)
    return path, expected
