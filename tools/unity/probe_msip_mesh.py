"""Lokalna próba MSIP I3S 1.9, bez zmiany produkcyjnego eksportera budynków.

Obsługuje wyłącznie schemat usługi Mesh2023_84_WSL3: nieskompresowane
position/uv0 i tekstury JPEG. Dane oraz wynik trafiają do ignorowanego data/.
"""

import argparse
import gzip
import hashlib
import json
import logging
import ssl
import struct
import urllib.request
from pathlib import Path

import certifi
import numpy as np

from krakbus.viz.geo import to_xz

LOG = logging.getLogger(__name__)
SERVICE = "https://tiles-eu1.arcgis.com/svTzSt3AvH7sK6q9/arcgis/rest/services/Mesh2023_84_WSL3/SceneServer"


def ecef(lon, lat, height):
    lon, lat = np.radians(lon), np.radians(lat)
    a, e2 = 6378137.0, 6.69437999014e-3
    n = a / np.sqrt(1 - e2 * np.sin(lat) ** 2)
    return np.array(
        [
            (n + height) * np.cos(lat) * np.cos(lon),
            (n + height) * np.cos(lat) * np.sin(lon),
            (n * (1 - e2) + height) * np.sin(lat),
        ]
    )


def rotation(q):
    x, y, z, w = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lat", type=float, default=50.0603)
    parser.add_argument("--lon", type=float, default=19.9239)
    parser.add_argument("--radius", type=float, default=110)
    parser.add_argument("--out", type=Path, default=Path("data/msip_mesh_probe"))
    parser.add_argument("--max-tiles", type=int, default=160)
    parser.add_argument("--lod-up", type=int, default=0)
    parser.add_argument("--cache-dir", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.lod_up < 0:
        parser.error("--lod-up nie może być ujemne")
    cache = args.cache_dir or args.out / "cache"
    args.out.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    context = ssl.create_default_context(cafile=certifi.where())
    requests = []

    def fetch(url):
        path = cache / hashlib.sha256(url.encode()).hexdigest()
        if not path.exists():
            with urllib.request.urlopen(url, context=context, timeout=40) as response:
                payload = response.read()
            if payload[:2] == b"\x1f\x8b":
                payload = gzip.decompress(payload)
            path.write_bytes(payload)
        data = path.read_bytes()
        requests.append(
            {"url": url, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        )
        return data

    def get_json(url):
        return json.loads(fetch(url))

    service = get_json(SERVICE + "?f=pjson")
    layer = service["layers"][0]
    if layer["store"]["defaultGeometrySchema"]["ordering"] != ["position", "uv0"]:
        raise ValueError("Nieobsługiwany schemat geometrii")
    item = get_json(
        "https://www.arcgis.com/sharing/rest/content/items/"
        + service["serviceItemId"]
        + "?f=json"
    )
    (args.out / "service.json").write_text(json.dumps(service, indent=2))
    (args.out / "item.json").write_text(json.dumps(item, indent=2))
    pages = {}
    layer_url = SERVICE + "/layers/0"
    target = ecef(args.lon, args.lat, 220)

    def node(index):
        page = index // layer["nodePages"]["nodesPerPage"]
        if page not in pages:
            pages[page] = get_json(f"{layer_url}/nodepages/{page}")["nodes"]
        return pages[page][index % layer["nodePages"]["nodesPerPage"]]

    def intersects(n):
        box = n["obb"]
        # OBB jest obrócony względem ECEF; promień próby rozszerza każdą oś.
        delta = rotation(box["quaternion"]).T @ (target - ecef(*box["center"]))
        return bool(np.all(np.abs(delta) <= np.array(box["halfSize"]) + args.radius))

    stack, selected = [0], []
    while stack:
        current = node(stack.pop())
        if not intersects(current):
            continue
        children = current.get("children", [])
        if children:
            stack.extend(children)
        elif "mesh" in current:
            selected.append(current)
    leaves = selected
    if args.lod_up:
        ancestors = {}
        for current in leaves:
            for _ in range(args.lod_up):
                if "parentIndex" not in current:
                    break
                parent = node(current["parentIndex"])
                if "mesh" not in parent:
                    break
                current = parent
            ancestors[current["index"]] = current
        selected = []
        for current in ancestors.values():
            parent = current
            while "parentIndex" in parent:
                parent = node(parent["parentIndex"])
                if parent["index"] in ancestors:
                    break
            else:
                selected.append(current)
    LOG.info(
        "Wybrano %s kafelków (LOD w górę: %s), indeks: %s stron",
        len(selected),
        args.lod_up,
        len(pages),
    )
    if not selected or len(selected) > args.max_tiles:
        raise ValueError(f"Liczba kafelków poza limitem: {len(selected)}")
    output = args.out / "export"
    output.mkdir(exist_ok=True)
    records = []
    for i, n in enumerate(selected):
        resource = n["mesh"]["geometry"]["resource"]
        base = f"{layer_url}/nodes/{resource}"
        legacy = get_json(base + "?f=pjson")
        raw = fetch(base + "/geometries/0")
        count, features = struct.unpack_from("<II", raw)
        if count != n["mesh"]["geometry"]["vertexCount"] or count % 3:
            raise ValueError("Niezgodna liczba wierzchołków")
        if len(raw) != 8 + count * 20 + features * 16:
            raise ValueError("Nieobsługiwany układ bufora")
        positions = (
            np.frombuffer(raw, dtype="<f4", count=count * 3, offset=8)
            .reshape(-1, 3)
            .astype(float)
        )
        uv = np.frombuffer(
            raw, dtype="<f4", count=count * 2, offset=8 + count * 12
        ).reshape(-1, 2)
        # Legacy I3S: offset pozycji w vertexCRS względem środka mbs.
        positions += np.array(legacy["mbs"][:3])
        x, z = to_xz(positions[:, 1], positions[:, 0])
        vertices = np.column_stack([x, positions[:, 2] - 200, z]).astype("<f4")
        if not np.isfinite(vertices).all() or not np.isfinite(uv).all():
            raise ValueError("Nieskończone współrzędne")
        if np.ptp(vertices[:, 0]) > 1500 or np.ptp(vertices[:, 2]) > 1500:
            raise ValueError("Nieoczekiwana skala kafelka - sprawdź interpretację CRS")
        stem = f"tile_{resource}"
        with (output / f"{stem}.bin").open("wb") as stream:
            stream.write(struct.pack("<i", count))
            stream.write(vertices.tobytes())
            stream.write(uv.astype("<f4").tobytes())
        texture = fetch(base + "/textures/0")
        if texture[:2] != b"\xff\xd8":
            raise ValueError("Oczekiwano tekstury JPEG")
        (output / f"{stem}.jpg").write_bytes(texture)
        records.append(
            {
                "resource": resource,
                "file": f"{stem}.bin",
                "texture": f"{stem}.jpg",
                "vertices": count,
                "min": vertices.min(axis=0).tolist(),
                "max": vertices.max(axis=0).tolist(),
                "source_center": legacy["mbs"][:3],
                "texture_bytes": len(texture),
            }
        )
        LOG.info("%s/%s: %s, %s trójkątów", i + 1, len(selected), resource, count // 3)
    manifest = {
        "source": SERVICE,
        "attribution": "Model mesh Krakowa 2023: Urząd Miasta Krakowa, MSIP",
        "origin": {"lat": 50.0617, "lon": 19.9373},
        "height_origin_m": 200,
        "source_vertical_datum": "gravity_related_height; brak identyfikatora datum w usłudze",
        "center": [args.lon, args.lat],
        "radius_m": args.radius,
        "lod_up": args.lod_up,
        "source_leaf_resources": [n["mesh"]["geometry"]["resource"] for n in leaves],
        "tiles": records,
        "triangles": sum(r["vertices"] // 3 for r in records),
        "requests": requests,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False)
    )
    LOG.info("Gotowe: %s, trójkąty: %s", output, manifest["triangles"])


if __name__ == "__main__":
    main()
