"""Warm-start retry linii: parametry linii sąsiedniej albo mediana korytarza."""

import statistics
from pathlib import Path

import yaml

from krakbus.calib.snapshot import load_network, verify_snapshot


def flat_params(params: dict) -> dict[str, float]:
    """Spłaszcza parametry lokalne linii do nazw przestrzeni dopasowania.

    Args:
        params: Słownik `drift_s_per_min`, `eta` i `loop` w formacie
            `routes/<id>.yaml` rejestru.

    Returns:
        Parametry `drift.<pora>`, `eta.<klucz>` i `loop.<klucz>` jako liczby.
    """
    return {
        **{f"drift.{k}": float(v) for k, v in params["drift_s_per_min"].items()},
        **{f"eta.{k}": float(v) for k, v in params["eta"].items()},
        **{f"loop.{k}": float(v) for k, v in params["loop"].items()},
    }


def route_segments(snapshot: Path) -> dict[str, set[tuple[str, str]]]:
    """Zbiera skierowane odcinki każdej linii z sieci dni calib migawki.

    Args:
        snapshot: Katalog migawki z siecią `network/<dzień>/` dla dni calib.

    Returns:
        Dla każdej linii zbiór par `(from_stop, to_stop)` jej kursów.
    """
    result: dict[str, set[tuple[str, str]]] = {}
    for day in verify_snapshot(snapshot)["metadata"]["split"]["calib"]:
        net = load_network(snapshot, day)
        # seg_id = -1 oznacza ostatni przystanek kursu, bez odcinka wychodzącego.
        rows = net.stop_times.loc[net.stop_times.seg_id >= 0, ["trip_id", "seg_id"]]
        rows = rows.assign(
            route_id=rows.trip_id.map(net.trips.route_id).astype(str),
            from_stop=rows.seg_id.map(net.segments.from_stop).astype(str),
            to_stop=rows.seg_id.map(net.segments.to_stop).astype(str),
        )
        for route, group in rows.groupby("route_id"):
            result.setdefault(route, set()).update(
                zip(group.from_stop, group.to_stop, strict=True)
            )
    return result


def accepted_params(registry: Path) -> dict[str, dict[str, float]]:
    """Wczytuje spłaszczone parametry wszystkich linii z modelem w rejestrze.

    Args:
        registry: Katalog rejestru z plikami `routes/<id>.yaml`.

    Returns:
        Parametry według identyfikatora linii.
    """
    result = {}
    for path in sorted((registry / "routes").glob("*.yaml")):
        payload = yaml.safe_load(path.read_text())
        result[str(payload["route_id"])] = flat_params(payload["params"])
    return result


def choose_warm_start(
    route: str,
    accepted: dict[str, dict[str, float]],
    segments: dict[str, set],
    corridor: list[str],
    min_shared: int,
) -> dict:
    """Wybiera wartości startowe retry z linii sąsiedniej lub mediany korytarza.

    Sąsiadem jest zaakceptowana linia o największej liczbie wspólnych skierowanych
    odcinków, co najmniej `min_shared`; remis rozstrzyga mniejszy `route_id`. Wybór
    zależy tylko od rejestru i sieci calib, nie od valid ani od wyników retry.

    Args:
        route: Linia ponawiana.
        accepted: Spłaszczone parametry linii z modelem w rejestrze.
        segments: Skierowane odcinki linii z `route_segments`.
        corridor: Linie korytarza do mediany zapasowej.
        min_shared: Minimalna liczba wspólnych odcinków sąsiada.

    Returns:
        Słownik `values` (8 parametrów lokalnych) i `source` z pochodzeniem.

    Raises:
        ValueError: Brak sąsiada i brak linii korytarza w rejestrze.
    """
    own = segments.get(route, set())
    candidates = sorted(
        (-len(own & segments.get(other, set())), other)
        for other in accepted
        if other != route
    )
    if candidates and -candidates[0][0] >= min_shared:
        shared, neighbour = candidates[0]
        return {
            "values": dict(accepted[neighbour]),
            "source": {
                "kind": "neighbour",
                "route": neighbour,
                "shared_segments": -shared,
            },
        }
    members = sorted(r for r in map(str, corridor) if r in accepted and r != route)
    if not members:
        raise ValueError(f"brak sąsiada i linii korytarza do warm-startu linii {route}")
    names = accepted[members[0]]
    return {
        "values": {
            name: float(statistics.median(accepted[r][name] for r in members))
            for name in names
        },
        "source": {"kind": "corridor_median", "routes": members},
    }
