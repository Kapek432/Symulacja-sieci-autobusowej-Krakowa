"""Indeks i lokalne siatki natywnych LOD MSIP dla korytarza GTFS 179."""

import argparse
import concurrent.futures
import gzip
import hashlib
import json
import logging
import ssl
import struct
import threading
import time
import urllib.request
from pathlib import Path

import certifi
import numpy as np
from shapely import Point
from shapely.geometry import LineString
from shapely.ops import unary_union

from krakbus.viz.geo import to_xz
from krakbus.viz.msip import ancestor_frontier

LOG = logging.getLogger(__name__)
HOST = "https://tiles-eu1.arcgis.com/svTzSt3AvH7sK6q9/arcgis/rest/services"


class Cache:
    def __init__(self, root):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.context = ssl.create_default_context(cafile=certifi.where())
        self.downloaded = 0
        self.lock = threading.Lock()

    def read(self, url):
        path = self.root / hashlib.sha256(url.encode()).hexdigest()
        if path.exists():
            return path.read_bytes()
        for attempt in range(3):
            try:
                with urllib.request.urlopen(
                    url, context=self.context, timeout=40
                ) as response:
                    data = response.read(64 * 1024 * 1024 + 1)
                if len(data) > 64 * 1024 * 1024:
                    raise ValueError("Zbyt duża odpowiedź MSIP")
                if data[:2] == b"\x1f\x8b":
                    data = gzip.decompress(data)
                with self.lock:
                    self.downloaded += len(data)
                    if self.downloaded > 2 * 1024**3:
                        raise ValueError(
                            "Przekroczono limit 2 GiB nowych odpowiedzi w jednym przebiegu"
                        )
                temporary = path.with_suffix(f".{threading.get_ident()}.tmp")
                temporary.write_bytes(data)
                temporary.replace(path)
                return data
            except OSError, TimeoutError:
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)

    def json(self, url):
        result = json.loads(self.read(url))
        if "error" in result:
            raise ValueError(f"Błąd MSIP: {result['error']}")
        return result


class Layer:
    def __init__(self, part, cache, pool):
        self.part, self.cache, self.pool = part, cache, pool
        self.base = f"{HOST}/Mesh2023_84_WSL{part}/SceneServer"
        self.service = cache.json(self.base + "?f=pjson")
        self.layer = self.service["layers"][0]
        if self.layer["store"]["defaultGeometrySchema"]["ordering"] != [
            "position",
            "uv0",
        ]:
            raise ValueError("Nieobsługiwany schemat I3S")
        self.size = self.layer["nodePages"]["nodesPerPage"]
        self.pages = {}

    def prefetch(self, indices):
        pages = sorted({i // self.size for i in indices} - self.pages.keys())
        futures = {
            p: self.pool.submit(self.cache.json, f"{self.base}/layers/0/nodepages/{p}")
            for p in pages
        }
        for page, future in futures.items():
            self.pages[page] = future.result()["nodes"]

    def node(self, index):
        self.prefetch([index])
        return self.pages[index // self.size][index % self.size]

    def leaves(self, roots, corridor=None):
        pending, leaves, seen = list(roots), [], set()
        while pending:
            self.prefetch(pending)
            following = []
            for index in pending:
                if index in seen:
                    raise ValueError("Powtórzony węzeł/cykl w hierarchii I3S")
                seen.add(index)
                n = self.node(index)
                if corridor is not None:
                    lon, lat, _ = n["obb"]["center"]
                    x, z = to_xz(lat, lon)
                    radius = np.linalg.norm(n["obb"]["halfSize"])
                    if corridor.distance(Point(float(x), float(z))) > radius:
                        continue
                if n.get("children"):
                    following.extend(n["children"])
                elif "mesh" in n:
                    leaves.append(index)
            pending = following
        return leaves


def export_asset(cache, record, out):
    part, resource = record["part"], record["resource"]
    base = f"{HOST}/Mesh2023_84_WSL{part}/SceneServer/layers/0/nodes/{resource}"
    legacy = cache.json(base + "?f=pjson")
    raw = cache.read(base + "/geometries/0")
    count, features = struct.unpack_from("<II", raw)
    if count % 3 or len(raw) != 8 + count * 20 + features * 16:
        raise ValueError("Niezgodny bufor geometrii I3S")
    pos = (
        np.frombuffer(raw, dtype="<f4", count=3 * count, offset=8)
        .reshape(-1, 3)
        .astype(float)
    )
    pos += np.array(legacy["mbs"][:3])
    x, z = to_xz(pos[:, 1], pos[:, 0])
    vertices = np.column_stack([x, pos[:, 2] - 200, z]).astype("<f4")
    uv = np.frombuffer(raw, dtype="<f4", count=2 * count, offset=8 + 12 * count)
    if not np.isfinite(vertices).all() or not np.isfinite(uv).all():
        raise ValueError("Nieskończone współrzędne")
    mesh = struct.pack("<i", count) + vertices.tobytes() + uv.tobytes()
    texture = cache.read(base + "/textures/0")
    if texture[:2] != b"\xff\xd8":
        raise ValueError("Oczekiwano tekstury JPEG")
    key = record["key"]
    (out / f"{key}.bin").write_bytes(mesh)
    (out / f"{key}.jpg").write_bytes(texture)
    return {
        **record,
        "vertices": count,
        "triangles": count // 3,
        "rect": [
            float(vertices[:, 0].min()),
            float(vertices[:, 2].min()),
            float(vertices[:, 0].max()),
            float(vertices[:, 2].max()),
        ],
        "mesh_sha256": hashlib.sha256(mesh).hexdigest(),
        "texture_sha256": hashlib.sha256(texture).hexdigest(),
        "mesh_file": f"{key}.bin",
        "texture_file": f"{key}.jpg",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/msip_179"))
    parser.add_argument(
        "--cache", type=Path, default=Path("data/msip_mesh_probe/cache")
    )
    parser.add_argument(
        "--network",
        type=Path,
        default=Path("unity/Assets/StreamingAssets/data/m6_city/network.json"),
    )
    parser.add_argument("--margin", type=float, default=180)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args.out.mkdir(parents=True, exist_ok=True)
    cache = Cache(args.cache)
    plan_path = args.out / "index.json"
    network = json.loads(args.network.read_text())
    lines = [
        LineString(list(zip(e["points"][::2], e["points"][1::2])))
        for e in network["segments"]
        if "179" in e["routes"]
    ]
    corridor = unary_union(lines).buffer(args.margin)
    network_sha = hashlib.sha256(args.network.read_bytes()).hexdigest()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        if plan_path.exists():
            plan = json.loads(plan_path.read_text())
            if plan["network_sha256"] != network_sha or plan["margin_m"] != args.margin:
                raise ValueError("Istniejący indeks ma inne dane lub margines")
        else:
            assets, groups, services = {}, [], []
            for part in range(1, 6):
                layer = Layer(part, cache, pool)
                extent = layer.layer["fullExtent"]
                x0, z0 = to_xz(extent["ymin"], extent["xmin"])
                x1, z1 = to_xz(extent["ymax"], extent["xmax"])
                from shapely import box

                if not corridor.intersects(
                    box(float(x0), float(z0), float(x1), float(z1))
                ):
                    LOG.info("WSL%s poza korytarzem", part)
                    continue
                leaves = layer.leaves([0], corridor)
                coarse = ancestor_frontier(leaves, layer.node, 4)
                for index in sorted(coarse):
                    # Pełni potomkowie zapewniają pokrycie zastępowanego modelu, również na brzegu korytarza.
                    descendants = layer.leaves([index])
                    detail = ancestor_frontier(descendants, layer.node, 2, root=index)
                    keys = []
                    for i in [index, *sorted(detail)]:
                        n = layer.node(i)
                        resource = n["mesh"]["geometry"]["resource"]
                        key = f"w{part}_{resource}"
                        assets[key] = {
                            "key": key,
                            "part": part,
                            "resource": resource,
                            "node_index": i,
                        }
                        keys.append(key)
                    groups.append(
                        {
                            "id": f"w{part}_g{index}",
                            "coarse": keys[0],
                            "detail": sorted(set(keys[1:])),
                        }
                    )
                item_id = layer.service["serviceItemId"]
                item = cache.json(
                    f"https://www.arcgis.com/sharing/rest/content/items/{item_id}?f=json"
                )
                services.append({"part": part, "url": layer.base, "item": item})
                LOG.info(
                    "WSL%s: %s liści, %s grup, %s stron indeksu",
                    part,
                    len(leaves),
                    len(coarse),
                    len(layer.pages),
                )
            plan = {
                "schema_version": 1,
                "route": "179",
                "margin_m": args.margin,
                "network_sha256": network_sha,
                "network": str(args.network),
                "groups": groups,
                "assets": list(assets.values()),
                "services": services,
                "route_lines": [list(line.coords) for line in lines],
                "corridor_bounds": list(corridor.bounds),
            }
            plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2))
        LOG.info("Indeks: %s grup, %s paczek", len(plan["groups"]), len(plan["assets"]))
        if not args.download:
            return
        out = args.out / "export"
        out.mkdir(exist_ok=True)
        futures = [
            pool.submit(export_asset, cache, record, out) for record in plan["assets"]
        ]
        exported = []
        for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
            exported.append(future.result())
            if i % 20 == 0 or i == len(futures):
                LOG.info(
                    "Wyeksportowano %s/%s, nowe odpowiedzi %.1f MiB",
                    i,
                    len(futures),
                    cache.downloaded / 1024**2,
                )
        by_key = {r["key"]: r for r in exported}
        for group in plan["groups"]:
            rects = [by_key[key]["rect"] for key in {group["coarse"], *group["detail"]}]
            group["rect"] = [
                min(r[0] for r in rects),
                min(r[1] for r in rects),
                max(r[2] for r in rects),
                max(r[3] for r in rects),
            ]
        manifest = {
            **plan,
            "assets": sorted(exported, key=lambda r: r["key"]),
            "height_origin_m": 200,
            "origin": {"lat": 50.0617, "lon": 19.9373},
            "attribution": "Urząd Miasta Krakowa / MSIP, model 2023",
        }
        (out / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2)
        )


if __name__ == "__main__":
    main()
