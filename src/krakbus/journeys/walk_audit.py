"""Konserwatywny audyt topologii OSM przed przygotowaniem rzeczywistych dojść."""

import math
from itertools import pairwise


def audit_osm_walks(source: dict) -> dict:
    """Wyznacza kandydackie krawędzie i jawne braki modelowania danych OSM.

    Nie tworzy przyłączeń przystanków ani wejść. Wynik zawsze wymaga audytu
    terenowego/mapowego i nie jest zatwierdzonym wejściem pełnego porównania.
    Połączenie wynika z identyfikatora węzła OSM, nie przecięcia geometrii.

    Args:
        source: Pełna odpowiedź Overpass out body geom z elements. Wymaga nodes
            i geometry dla dróg oraz osobnych węzłów barier/wejść/wind w obszarze.
            Drogi piesze footway/pedestrian/steps dopuszcza domyślnie; inne
            wymagają jawnego foot=yes/designated/permissive. Obszary i niejasne
            ograniczenia wymagają osobnego modelowania.

    Returns:
        Słownik z routing_ready=False, eligible_way_ids, excluded_ways,
        review_nodes, coordinates (lat/lon), liczbą components i candidate_graph
        (nodes oraz skierowane links o długościach w metrach po kuli o promieniu
        6371008,8 m). Bariery, wejścia i windy rozcinają kandydackie krawędzie.
        Brak obiektu węzła w elements nie potwierdza braku bariery w terenie.

    Raises:
        ValueError: Niepełna odpowiedź, powtórzone identyfikatory dróg, brak
            geometrii lub niespójne/nieskończone współrzędne tego samego węzła.
    """
    if source.get("remark") or not isinstance(source.get("elements"), list):
        raise ValueError("Niepełna odpowiedź OSM")
    elements = source["elements"]
    review_nodes = set()
    for obj in elements:
        if obj.get("type") == "node":
            tags = obj.get("tags", {})
            if (
                "barrier" in tags
                or "entrance" in tags
                or tags.get("highway") == "elevator"
                or tags.get("access") in {"no", "private"}
                or tags.get("foot") in {"no", "private"}
            ):
                review_nodes.add(obj["id"])
    coordinates, links, eligible, excluded = {}, [], [], []
    seen_ways = set()
    for obj in elements:
        if obj.get("type") != "way":
            continue
        wid, tags = obj["id"], obj.get("tags", {})
        if wid in seen_ways:
            raise ValueError("Powtórzona droga OSM")
        seen_ways.add(wid)
        foot = tags.get("foot", tags.get("access", "yes"))
        explicit = tags.get("foot") in {"yes", "designated", "permissive"}
        reason = None
        if foot not in {"yes", "designated", "permissive"}:
            reason = "access_requires_review"
        elif tags.get("area") == "yes":
            reason = "area_requires_model"
        elif any(k.endswith(":conditional") for k in tags) or "opening_hours" in tags:
            reason = "conditional_requires_review"
        elif (
            tags.get("highway") not in {"footway", "pedestrian", "steps"}
            and not explicit
        ):
            reason = "road_or_path_requires_policy"
        elif (
            tags.get("oneway:foot", "no") not in {"no", "yes", "-1"}
            or "foot:forward" in tags
            or "foot:backward" in tags
        ):
            reason = "direction_requires_review"
        if reason:
            excluded.append({"way_id": wid, "reason": reason})
            continue
        nodes, geometry = obj.get("nodes", []), obj.get("geometry", [])
        if len(nodes) < 2 or len(nodes) != len(geometry):
            raise ValueError("Brak pełnej geometrii drogi pieszej")
        for nid, point in zip(nodes, geometry, strict=True):
            lat, lon = point["lat"], point["lon"]
            if (
                not math.isfinite(lat)
                or not math.isfinite(lon)
                or not -90 <= lat <= 90
                or not -180 <= lon <= 180
            ):
                raise ValueError("Niepoprawne współrzędne OSM")
            key = f"osm:{nid}"
            if key in coordinates and coordinates[key] != [lat, lon]:
                raise ValueError("Sprzeczne współrzędne węzła OSM")
            coordinates[key] = [lat, lon]
        eligible.append(wid)
        for a, b in pairwise(nodes):
            if a in review_nodes or b in review_nodes or a == b:
                continue
            u, v = f"osm:{a}", f"osm:{b}"
            lat1, lon1 = map(math.radians, coordinates[u])
            lat2, lon2 = map(math.radians, coordinates[v])
            h = (
                math.sin((lat2 - lat1) / 2) ** 2
                + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
            )
            length = 2 * 6371008.8 * math.asin(math.sqrt(min(1, h)))
            direction = tags.get("oneway:foot", "no")
            pairs = [(v, u)] if direction == "-1" else [(u, v)]
            if direction == "no":
                pairs.append((v, u))
            links.extend(
                {"from_node": x, "to_node": y, "distance_m": length} for x, y in pairs
            )
    # Słabe składowe służą wyłącznie audytowi topologii. Nie oznaczają
    # osiągalności kierunkowej ani potwierdzenia wykonalności dojścia.
    parent = {node: node for node in coordinates}

    def find(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for edge in links:
        parent[find(edge["from_node"])] = find(edge["to_node"])
    return {
        "routing_ready": False,
        "eligible_way_ids": sorted(eligible),
        "excluded_ways": sorted(excluded, key=lambda x: x["way_id"]),
        "review_nodes": sorted(review_nodes),
        "coordinates": coordinates,
        "components": len({find(node) for node in coordinates}),
        "candidate_graph": {"nodes": sorted(coordinates), "links": links},
    }
