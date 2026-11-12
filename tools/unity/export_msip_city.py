"""Eksportuje ograniczoną hierarchię pięciu części MSIP z natywnym LOD."""

import argparse
import concurrent.futures
import hashlib
import json
import logging
from pathlib import Path

import numpy as np
from export_msip_corridor import Cache, Layer, export_asset

from krakbus.viz.msip import obb_planar_radius

LOG = logging.getLogger(__name__)


def cached_export(cache, record, out):
    stamp = out / (record["key"] + ".json")
    if stamp.exists():
        saved = json.loads(stamp.read_text())
        if all(saved.get(key) == value for key, value in record.items()) and all(
            (out / saved[kind + "_file"]).exists()
            and hashlib.sha256((out / saved[kind + "_file"]).read_bytes()).hexdigest()
            == saved[kind + "_sha256"]
            for kind in ("mesh", "texture")
        ):
            return saved
    result = export_asset(cache, record, out)
    stamp.write_text(json.dumps(result) + "\n")
    return result


def select_tree(layer, radius_limit):
    nodes, pending = {}, [0]
    while pending:
        layer.prefetch(pending)
        following = []
        for index in pending:
            if index in nodes:
                raise ValueError("Cykl lub powtórzony węzeł I3S")
            node = dict(layer.node(index))
            obb = node["obb"]
            radius = obb_planar_radius(
                obb["center"], obb["halfSize"], obb["quaternion"]
            )
            if "mesh" in node and radius <= radius_limit:
                node["children"] = []
            nodes[index] = node
            following.extend(node.get("children", []))
        pending = following
        if len(nodes) > 30000:
            raise ValueError("Przekroczono limit 30000 węzłów indeksu")

    selected = []

    def compact(index):
        node = nodes[index]
        descendants = node.get("children", [])
        children = [key for child in descendants for key in compact(child)]
        if "mesh" not in node:
            # I3S zawiera również puste liście i organizacyjne węzły bez siatki.
            return children
        if len(descendants) == 1 and len(children) == 1:
            return children
        key = f"w{layer.part}_{node['mesh']['geometry']['resource']}"
        selected.append(
            {
                "key": key,
                "children": children,
                "refine_height": max(
                    600,
                    obb_planar_radius(
                        node["obb"]["center"],
                        node["obb"]["halfSize"],
                        node["obb"]["quaternion"],
                    )
                    * 1.5,
                ),
                "part": layer.part,
                "node_index": node["index"],
                "resource": node["mesh"]["geometry"]["resource"],
                "vertex_hint": node["mesh"]["geometry"]["vertexCount"],
            }
        )
        return [key]

    roots = compact(0)
    if not roots:
        raise ValueError("Brak geometrii części MSIP")
    return roots, selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/msip_city"))
    parser.add_argument(
        "--cache", type=Path, default=Path("data/msip_mesh_probe/cache")
    )
    parser.add_argument("--leaf-radius", type=float, default=600)
    parser.add_argument("--download", action="store_true")
    parser.add_argument(
        "--network",
        type=Path,
        default=Path("unity/Assets/StreamingAssets/data/m6_city/network.json"),
    )
    args = parser.parse_args()
    if args.leaf_radius < 100 or not np.isfinite(args.leaf_radius):
        raise ValueError("Promień liścia musi być skończony i nie mniejszy niż 100 m")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args.out.mkdir(parents=True, exist_ok=True)
    cache = Cache(args.cache)
    plan_path = args.out / "index.json"
    network_sha = hashlib.sha256(args.network.read_bytes()).hexdigest()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        if plan_path.exists():
            plan = json.loads(plan_path.read_text())
            if (
                plan["network_sha256"] != network_sha
                or plan["leaf_radius_m"] != args.leaf_radius
                or plan.get("selection_metric") != "planar_obb_v1"
            ):
                raise ValueError("Istniejący indeks ma inne dane lub promień")
        else:
            roots, records, services = [], [], []
            for part in range(1, 6):
                layer = Layer(part, cache, pool)
                roots_part, selected = select_tree(layer, args.leaf_radius)
                roots.extend(roots_part)
                records.extend(selected)
                services.append(
                    {
                        "part": part,
                        "url": layer.base,
                        "extent": layer.layer["fullExtent"],
                        "serviceItemId": layer.service["serviceItemId"],
                        "licenseInfo": layer.service.get("licenseInfo"),
                    }
                )
                LOG.info(
                    "WSL%s: %s zasobów hierarchii, %s stron indeksu",
                    part,
                    len(selected),
                    len(layer.pages),
                )
            plan = {
                "schema_version": 1,
                "leaf_radius_m": args.leaf_radius,
                "selection_metric": "planar_obb_v1",
                "roots": roots,
                "assets": records,
                "services": services,
                "network_sha256": network_sha,
                "network": str(args.network),
            }
            plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
        leaves = sum(not node["children"] for node in plan["assets"])
        vertices = sum(node["vertex_hint"] for node in plan["assets"])
        LOG.info(
            "Indeks: %s zasobów, %s liści, %.2f mln wierzchołków łącznie",
            len(plan["assets"]),
            leaves,
            vertices / 1e6,
        )
        if not args.download:
            return
        out = args.out / "export"
        out.mkdir(exist_ok=True)
        exported = []
        for start in range(0, len(plan["assets"]), 64):
            batch = plan["assets"][start : start + 64]
            exported.extend(
                pool.map(lambda record: cached_export(cache, record, out), batch)
            )
            status = {
                "phase": "exporting",
                "exported": len(exported),
                "total": len(plan["assets"]),
                "new_bytes": cache.downloaded,
            }
            (args.out / "export_status.json").write_text(json.dumps(status) + "\n")
            LOG.info(
                "Wyeksportowano %s/%s, nowe odpowiedzi %.1f MiB",
                len(exported),
                len(plan["assets"]),
                cache.downloaded / 1024**2,
            )
            if cache.downloaded > 1500 * 1024**2 and len(exported) < len(
                plan["assets"]
            ):
                LOG.info("Punkt wznowienia przed limitem 2 GiB; ponów tę samą komendę")
                return
        by_key = {asset["key"]: asset for asset in exported}
        tree = []
        for asset in exported:
            tree.append(
                {
                    key: asset[key]
                    for key in ("key", "children", "refine_height", "rect")
                }
            )
        rects = [by_key[key]["rect"] for key in plan["roots"]]
        bounds = [
            min(r[0] for r in rects),
            min(r[1] for r in rects),
            max(r[2] for r in rects),
            max(r[3] for r in rects),
        ]
        manifest = {
            **plan,
            "assets": sorted(exported, key=lambda a: a["key"]),
            "nodes": sorted(tree, key=lambda n: n["key"]),
            "groups": [],
            "route_lines": [],
            "corridor_bounds": bounds,
            "height_origin_m": 200,
            "origin": {"lat": 50.0617, "lon": 19.9373},
            "attribution": "Urząd Miasta Krakowa / MSIP, model 2023",
        }
        (out / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        )
        (args.out / "export_status.json").write_text(
            json.dumps(
                {
                    "phase": "complete",
                    "exported": len(exported),
                    "total": len(exported),
                    "new_bytes": cache.downloaded,
                }
            )
            + "\n"
        )


if __name__ == "__main__":
    main()
