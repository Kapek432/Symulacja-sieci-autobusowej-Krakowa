"""Ranking calib, zweryfikowane modele per linia i coverage bez fallbacków."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.leave_line_out import calibration_identity
from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.sim.params import _route


def _counts(training):
    if "partition" not in training:
        raise ValueError("ranking wymaga jawnych ról partition=calib")
    frame = training.loc[
        training.partition.eq("calib") & np.isfinite(training.arr_delay_s)
    ]
    counts = frame.groupby("route_id").size().rename("n_good").reset_index()
    if counts.empty:
        raise ValueError("brak poprawnych przyjazdów calib")
    counts["route_id"] = counts.route_id.astype(str)
    return counts.sort_values(
        ["n_good", "route_id"], ascending=[False, True]
    ).reset_index(drop=True)


def rank_routes(training: pd.DataFrame, target: float) -> pd.DataFrame:
    """Wybiera najmniejszy prefiks rankingu osiągający docelowy udział zdarzeń calib.

    Args:
        training: Zdarzenia kalibracyjne z kluczem (`service_date`, `trip_id`,
            `stop_sequence`), metadanymi planu i opóźnieniami w sekundach.
        target: Wymagany udział poprawnych zdarzeń kalibracyjnych, w przedziale (0, 1].

    Returns:
        Linie z `n_good`, `event_share`, `cumulative_share` i flagą `selected`; udział
        dotyczy zdarzeń, nie liczby linii.

    Raises:
        ValueError: Gdy cel nie należy do (0, 1] lub brak poprawnych zdarzeń calib.
    """
    if not 0 < target <= 1:
        raise ValueError("cel coverage poza (0,1]")
    result = _counts(training)
    # Mianownikiem jest liczba poprawnych przyjazdów calib, nie liczba linii lub kursów.
    result["event_share"] = result.n_good / result.n_good.sum()
    result["cumulative_share"] = result.event_share.cumsum()
    # Porównanie udziału przed dodaniem linii włącza także linię przekraczającą próg.
    result["selected"] = result.cumulative_share.sub(result.event_share).lt(target)
    return result


def _verified_route(path, registry):
    payload = yaml.safe_load(path.read_text())
    route = str(payload["route_id"])
    require_loo_freeze(registry, [route])
    if payload.get("provenance", {}).get("model_hashes") != registry.hashes:
        raise ValueError("model linii nie odpowiada globalnym warstwom M3")
    _route(payload["params"], registry.base.model.periods)
    report = next((p for p in path.parents if (p / "snapshot.json").is_file()), None)
    if report is None:
        raise ValueError("model per linia wymaga zweryfikowanego raportu batch")
    record = verify_snapshot(report)
    if record["files"].get(str(path.relative_to(report))) != sha256(path):
        raise ValueError("model poza manifestem batch")
    if record["metadata"].get("model_hashes") != registry.hashes:
        raise ValueError("raport batch ma inne globalne warstwy")
    training = json.loads((report / "inputs/training-snapshot.json").read_text())
    identity = calibration_identity(training)
    parent_identity = training["metadata"].get("parent_training_identity")
    expected = yaml.safe_load((registry.root / "global.yaml").read_text())[
        "calibration"
    ]["calibration_identity"]
    # Pełny refit może używać samej rozszerzonej migawki. Jej dokładne SHA
    # mają pierwszeństwo przed odziedziczonym znacznikiem wcześniejszego treningu.
    # Parent pozostaje dopuszczony dla historycznego rozszerzania wsparcia.
    if identity != expected and parent_identity != expected:
        raise ValueError("model linii używa innych danych treningowych")
    success = [
        r
        for r in record["metadata"].get("results", [])
        if str(r["route_id"]) == route and r.get("status") == "ok"
    ]
    if len(success) != 1 or not np.isfinite(payload["provenance"]["best_value"]):
        raise ValueError("brak pojedynczego udanego wyniku per linia")
    prepared = path.parent / "prepared"
    preparation = verify_snapshot(prepared)
    contract = preparation["metadata"]["contract"]
    if (
        sha256(prepared / "snapshot.json")
        != payload["provenance"]["fit_prepared_sha256"]
        or contract.get("global_group_hashes") != registry.hashes
        or str(contract.get("route")) != route
        or contract.get("parameter_space") not in ("route", "route-retry")
    ):
        raise ValueError("niespójne pochodzenie modelu per linia")
    return route, {
        "report_sha256": sha256(report / "snapshot.json"),
        "route_sha256": sha256(path),
        "attempt": record["metadata"].get("attempt", "batch"),
    }


def build_registry(base: Path, route_artifacts: list[Path], output: Path) -> Path:
    """Łączy bazowy rejestr ze zweryfikowanymi modelami poszczególnych linii.

    Args:
        base: Katalog bazowego rejestru z modelami globalnymi i grupowymi.
        route_artifacts: Ścieżki modeli per linia z ukończonych, zweryfikowanych
            raportów kalibracji.
        output: Docelowy katalog artefaktu lub plik wynikowy.

    Returns:
        Katalog niezmiennej migawki rejestru z pochodzeniem zaakceptowanych modeli.
    """
    registry = ModelRegistry.load(base)
    previous = (
        verify_snapshot(base)["metadata"] if (base / "snapshot.json").exists() else {}
    )
    accepted = set(previous.get("accepted_routes", []))
    origins = dict(previous.get("route_origins", {}))
    sources = {name: base / name for name in ("global.yaml", "groups.yaml")}
    if (base / "loo_freeze.yaml").exists():
        sources["loo_freeze.yaml"] = base / "loo_freeze.yaml"
    sources.update(
        {f"routes/{route}.yaml": base / f"routes/{route}.yaml" for route in accepted}
    )
    for path in route_artifacts:
        path = Path(path)
        route, origin = _verified_route(path, registry)
        accepted.add(route)
        origins[route] = origin
        sources[f"routes/{route}.yaml"] = path
    return create_snapshot(
        output.parent,
        output.name,
        {
            "model_hashes": registry.hashes,
            "accepted_routes": sorted(accepted),
            "route_origins": origins,
        },
        {},
        sources,
    )


def coverage(
    training: pd.DataFrame, registry: Path, outcomes: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Mierzy pokrycie zdarzeń calib zaakceptowanymi modelami indywidualnymi.

    Args:
        training: Zdarzenia kalibracyjne z kluczem (`service_date`, `trip_id`,
            `stop_sequence`), metadanymi planu i opóźnieniami w sekundach.
        registry: Katalog rejestru zamrożonych modeli.
        outcomes: Opcjonalne wyniki kolejnych jobów z kolumnami `route_id` i
            `status`, w kolejności zapisu; ostatni wiersz linii ustala jej status.

    Returns:
        Tabela linii z udziałem poprawnych przyjazdów, flagą `calibrated`, źródłem
        parametrów i statusem: `ok`/`ok_retry` dla modeli z rejestru, ostatni status
        z `outcomes` (np. `low_n`, `failed`, `crashed`) albo `group_only`; linie bez
        przyjazdów mają udział zero i status `no_good_arrivals`.

    Raises:
        ValueError: Gdy brakuje jawnej partycji calib lub poprawnych przyjazdów.
    """
    reg = ModelRegistry.load(registry)
    metadata = (
        verify_snapshot(registry)["metadata"]
        if (registry / "snapshot.json").exists()
        else {}
    )
    accepted = set(metadata.get("accepted_routes", []))
    origins = metadata.get("route_origins", {})
    result = _counts(training)
    total = result.n_good.sum()
    routes = sorted(set(result.route_id) | set(reg.assignments))
    result = result.set_index("route_id").reindex(routes)
    result["n_good"] = result.n_good.fillna(0).astype(int)
    result = result.reset_index()
    result["calibrated"] = result.route_id.isin(accepted)
    result["event_share"] = result.n_good / total
    last = (
        {}
        if outcomes is None or outcomes.empty
        else outcomes.assign(route_id=outcomes.route_id.astype(str))
        .groupby("route_id")
        .status.last()
        .to_dict()
    )
    result["status"] = [
        (
            "ok_retry"
            if str(origins.get(route, {}).get("attempt", "")).startswith("retry-")
            else "ok"
        )
        if route in accepted
        # Fit `ok` poza rejestrem (np. po osiągnięciu celu) nadal oznacza fallback.
        else {"ok": "group_only"}.get(last.get(route), last.get(route, "group_only"))
        for route in result.route_id
    ]
    result.loc[result.n_good.eq(0), "status"] = "no_good_arrivals"
    _, sources = reg.resolve(result.route_id.tolist())
    result["source"] = result.route_id.map(sources)
    return result
