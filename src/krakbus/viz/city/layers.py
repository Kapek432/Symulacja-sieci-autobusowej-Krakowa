"""Spatially batched OSM meshes for each terrain tile and resolution."""

import json
from pathlib import Path

import shapely

from krakbus.viz.city.rasters import file_info
from krakbus.viz.export_osm import ATTRIBUTION, pack_mesh, triangulate, write_mesh
from krakbus.viz.osm_layers import LAYERS, _to_local, build_layers


class FeatureIndex:
    """Indeksuje obiekty OSM do zapytań o lokalne kafelki.

    Attributes:
        features: Źródłowe obiekty OSM w kolejności drzewa.
        tree: STRtree obrysów przeliczonych na współrzędne lokalne.
    """

    def __init__(self, features: list):
        """Buduje przestrzenny indeks obiektów OSM.

        Args:
            features: Obiekty z geometrią geograficzną do przeliczenia lokalnie.
        """
        self.features = features
        self.tree = shapely.STRtree([_to_local(f.geometry) for f in features])

    def query(self, rect, margin=30) -> list:
        """Wybiera kandydatów przecinających powiększoną obwiednię.

        Args:
            rect: Prostokąt (xmin, zmin, xmax, zmax) w metrach.
            margin: Margines zapytania w metrach.

        Returns:
            Lista obiektów-kandydatów; dokładne cięcie następuje przy eksporcie.
        """
        x0, z0, x1, z1 = rect
        return [
            self.features[int(i)]
            for i in self.tree.query(
                shapely.box(x0 - margin, z0 - margin, x1 + margin, z1 + margin)
            )
        ]


def export_osm_tile(
    tile: dict, features: list, terrain: dict, settings: dict, out: Path
) -> list[dict]:
    """Eksportuje warstwy OSM dla wszystkich poziomów kafelka.

    Args:
        tile: Rekord planu z id i lokalnym rect.
        features: Obiekty-kandydaci z indeksu przestrzennego.
        terrain: Wyeksportowane poziomy rastra i ich SHA.
        settings: Ustawienia siatek, dróg i tekstur ogólnych.
        out: Katalog roboczy generacji.

    Returns:
        Lista metadanych poziomów z plikami OSM i opcjonalną wypaloną teksturą mapy.
    """
    cfg = settings["osm_settings"]
    (Path(out) / tile["id"]).mkdir(parents=True, exist_ok=True)
    layers = build_layers(
        features,
        widths=cfg["widths_m"],
        lane_width_m=cfg["lane_width_m"],
        casing_m=cfg["casing_m"],
    )
    result = []
    rect = tile["rect"]
    for number, spec in enumerate(settings["levels"]):
        n = spec["grid_size"]
        step = ((rect[2] - rect[0]) / (n - 1), (rect[3] - rect[1]) / (n - 1))
        files, entries = {}, []
        for layer in LAYERS:
            geom = layers[layer]
            if number >= 2:
                if layer == "footway":
                    continue
                geom = shapely.simplify(geom, min(step) / 2, preserve_topology=True)
            tris = triangulate(geom, rect=rect, step=step)
            if not len(tris):
                continue
            vertices, indices = pack_mesh(tris)
            name = f"{tile['id']}/L{number}_{layer}.bin"
            write_mesh(Path(out) / name, vertices, indices)
            files[name] = file_info(Path(out) / name)
            entries.append(
                {
                    "layer": layer,
                    "file": name,
                    "vertices": len(vertices),
                    "indices": len(indices),
                    "sha256": files[name]["sha256"],
                }
            )
        raster = terrain["levels"][number]
        identity = raster["files"][raster["heights"]]["sha256"]
        manifest = {
            "schema_version": 1,
            "terrain_identity": identity,
            "meshes": entries,
            "attribution": ATTRIBUTION,
            "grid_size": n,
            "local_rect": rect,
        }
        name = f"{tile['id']}/L{number}_osm.json"
        (Path(out) / name).parent.mkdir(parents=True, exist_ok=True)
        (Path(out) / name).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        files[name] = file_info(Path(out) / name)
        item = {"osm": name, "files": files}
        if number >= 2:
            from krakbus.viz.city.overview import bake_level

            complete = raster | {"osm": name, "files": raster["files"] | files}
            baked = bake_level(
                Path(out), complete, settings.get("overview_texture_size", 256)
            )
            item.update(
                map_texture=baked["map_texture"],
                map_texture_size=baked["map_texture_size"],
            )
            item["files"] = files | {
                baked["map_texture"]: baked["files"][baked["map_texture"]]
            }
        result.append(item)
    return result
