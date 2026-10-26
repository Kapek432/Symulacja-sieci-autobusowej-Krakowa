"""Explicit approximate bridge deck profiles attached to network segment IDs."""

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString
from shapely.ops import substring

from krakbus.viz.osm_layers import _to_local


def make_height_sampler(manifest: dict, root: Path):
    """Tworzy sampler trójkątowego NMT najwyższej rozdzielczości.

    Interpolacja odpowiada przekątnej SW-NE terenu, a nie interpolacji biliniowej. Cache
    ogranicza liczbę wczytanych siatek.

    Args:
        manifest: Manifest miasta z prostokątami i poziomami kafelków.
        root: Katalog generacji zawierający siatki i maski.

    Returns:
        Funkcja sample(x, z) -> lokalna wysokość w metrach albo None.
    """
    tiles = {t["id"]: t for t in manifest["tiles"]}
    size = manifest["tile_size_m"]
    n = manifest["levels"][0]["grid_size"]

    @lru_cache(maxsize=16)
    def data(key):
        level = tiles[key]["levels"][0]
        return (
            np.fromfile(Path(root) / level["heights"], "<f4").reshape(n, n),
            np.fromfile(Path(root) / level["mask"], "uint8").reshape(n, n),
        )

    def sample(x, z):
        if not math.isfinite(x) or not math.isfinite(z):
            return None
        ix, iz = math.floor(x / size), math.floor(z / size)
        for dz in (0, -1):
            for dx in (0, -1):
                key = f"{ix + dx}_{iz + dz}"
                if key not in tiles:
                    continue
                x0, z0, x1, z1 = tiles[key]["rect"]
                if not x0 <= x <= x1 or not z0 <= z <= z1:
                    continue
                gx, gz = (x - x0) / size * (n - 1), (z - z0) / size * (n - 1)
                c, r = min(n - 2, int(gx)), min(n - 2, int(gz))
                h, mask = data(key)
                if not mask[r : r + 2, c : c + 2].all():
                    continue
                fx, fz = gx - c, gz - r
                sw, se, nw, ne = map(
                    float, (h[r, c], h[r, c + 1], h[r + 1, c], h[r + 1, c + 1])
                )
                # Wybór półkomórki SW-NE odtwarza płaszczyznę trójkąta Unity.
                # Biliniowe mieszanie czterech narożników dałoby inną powierzchnię.
                return (
                    sw + fx * (se - sw) + fz * (ne - se)
                    if fx >= fz
                    else sw + fz * (nw - sw) + fx * (ne - nw)
                )
        return None

    return sample


def export_bridge_profiles(
    network: dict,
    features: list,
    sample_height,
    out: Path,
    *,
    height_origin_m: float = 200,
) -> dict:
    """Zapisuje przybliżone profile pomostów przypisane do odcinków.

    Wysokość pomostu jest linią między próbkami przyczółków. To przybliżenie
    wizualizacji, nie pomiar konstrukcji ani zmiana czasu przejazdu.

    Args:
        network: Graf replayu z geometrią odcinków.
        features: Obiekty OSM, w tym drogi oznaczone bridge.
        sample_height: Sampler lokalnej wysokości NMT lub None dla braku pokrycia.
        out: Ścieżka JSON profili.
        height_origin_m: Odniesienie pionowe w metrach zapisane w metadanych.

    Returns:
        Profile i nierozstrzygnięte dopasowania z flagą approximation.
    """
    segments = []
    for entry in network["segments"]:
        points = np.asarray(entry["points"], dtype=float).reshape(-1, 2)
        if len(points) > 1:
            segments.append((entry, LineString(points)))
    tree = shapely.STRtree([line for _, line in segments])
    profiles, unresolved = [], []
    for f in features:
        if (
            f.tags.get("bridge", "no") in ("no", "false", "0")
            or "highway" not in f.tags
        ):
            continue
        line = _to_local(f.geometry)
        if line.geom_type != "LineString" or line.length < 5:
            continue
        a, b = line.interpolate(0), line.interpolate(line.length)
        for candidate in tree.query(line.buffer(15)):
            entry, route = segments[int(candidate)]
            if route.distance(a) > 15 or route.distance(b) > 15:
                continue
            start, end = sorted((route.project(a), route.project(b)))
            if end - start < line.length * 0.75 or end - start > line.length * 1.3:
                continue
            start, end = max(0, start - 8), min(route.length, end + 8)
            deck = substring(route, start, end)
            if deck.geom_type != "LineString":
                continue
            first, last = deck.coords[0], deck.coords[-1]
            h0, h1 = sample_height(*first), sample_height(*last)
            sid = entry["from_stop"] + ">" + entry["to_stop"]
            if h0 is None or h1 is None or not np.isfinite([h0, h1]).all():
                unresolved.append(
                    {
                        "osm_id": f.osm_id,
                        "segment_id": sid,
                        "reason": "missing_abutment_height",
                    }
                )
                continue
            points = []
            for xy in deck.coords:
                distance = deck.project(shapely.Point(xy))
                # Wysokość zmienia się liniowo po długości łuku między przyczółkami.
                points.append([*xy, float(h0 + (h1 - h0) * distance / deck.length)])
            profiles.append(
                {
                    "osm_id": f.osm_id,
                    "segment_id": sid,
                    "routes": entry["routes"],
                    "points": points,
                    "tolerance_m": 12,
                    "method": "linear_verified_abutment_NMT",
                }
            )
    result = {
        "schema_version": 1,
        "height_origin_m": height_origin_m,
        "approximation": True,
        "profiles": profiles,
        "unresolved": unresolved,
    }
    Path(out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
