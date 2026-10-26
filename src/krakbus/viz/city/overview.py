"""Bake distant OSM layers into a map texture without changing terrain geometry."""

import copy
import hashlib
import json
import logging
import os
import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from krakbus.viz.city.model import safe_path
from krakbus.viz.city.rasters import file_info
from krakbus.viz.export_osm import read_mesh

log = logging.getLogger(__name__)
PALETTE = {
    "green": (120, 185, 100),
    "water": (110, 160, 220),
    "footway": (225, 215, 190),
    "road_casing": (150, 150, 150),
    "road": (245, 245, 245),
}


def _checked(root: Path, level: dict, name: str) -> Path:
    path = root / safe_path(name)
    if not path.is_file() or file_info(path) != level["files"].get(name):
        raise ValueError(f"Brak/uszkodzony plik SHA: {name}")
    return path


def bake_level(root: Path, level: dict, size: int) -> dict:
    """Wypala mapę ogólną na nowej teksturze wybranego poziomu.

    Zachowuje alfę ortofotomapy i nie modyfikuje istniejących plików generacji. PNG jest
    podmieniany atomowo.

    Args:
        root: Katalog plików generacji.
        level: Metadane poziomu z ortofotomapą i siatkami OSM.
        size: Bok wynikowej tekstury w pikselach, od 16 do 4096.

    Returns:
        Kopia poziomu rozszerzona o map_texture i SHA nowego pliku.

    Raises:
        ValueError: Rozmiar, SHA wejść albo rozmiary siatki są niepoprawne.
    """
    root = Path(root)
    if not isinstance(size, int) or not 16 <= size <= 4096:
        raise ValueError("Niepoprawny rozmiar mapy")
    photo = Image.open(_checked(root, level, level["texture"])).convert("RGBA")
    photo = photo.resize((size, size), Image.Resampling.BILINEAR)
    pixels = np.asarray(photo).copy()
    rgb = pixels[:, :, :3].astype(float)
    # Luminancja zachowuje jasność; mniejsza saturacja ułatwia czytanie warstw OSM.
    lum = rgb @ np.array([0.299, 0.587, 0.114])
    pixels[:, :, :3] = (
        np.rint((lum[:, :, None] + (rgb - lum[:, :, None]) * 0.25) * 0.75)
        .clip(0, 255)
        .astype("uint8")
    )
    image = Image.fromarray(pixels).resize(
        (size * 2, size * 2), Image.Resampling.BILINEAR
    )
    draw = ImageDraw.Draw(image)
    osm = json.loads(_checked(root, level, level["osm"]).read_text())
    x0, z0, x1, z1 = osm["local_rect"]
    for layer, color in PALETTE.items():
        for entry in osm["meshes"]:
            if entry["layer"] != layer:
                continue
            vertices, indices = read_mesh(_checked(root, level, entry["file"]))
            if len(vertices) != entry["vertices"] or len(indices) != entry["indices"]:
                raise ValueError("Niepoprawna siatka OSM")
            xy = vertices.astype(float).copy()
            xy[:, 0] = (xy[:, 0] - x0) / (x1 - x0) * size * 2
            xy[:, 1] = (z1 - xy[:, 1]) / (z1 - z0) * size * 2
            for tri in indices.reshape(-1, 3):
                draw.polygon([tuple(p) for p in xy[tri]], fill=(*color, 255))
    image = image.resize((size, size), Image.Resampling.LANCZOS)
    image.putalpha(Image.fromarray(pixels[:, :, 3]))
    digest = hashlib.sha256(image.tobytes()).hexdigest()[:16]
    source = Path(level["texture"])
    name = str(source.with_name(source.stem + "_map_" + digest + ".png"))
    target = root / name
    # Atomic replacement detaches any hardlink and repairs a partial prior staging file.
    with tempfile.NamedTemporaryFile(
        prefix=".map-", suffix=".png", dir=target.parent, delete=False
    ) as file:
        temporary = Path(file.name)
    try:
        image.save(temporary, format="PNG")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    result = copy.deepcopy(level)
    result.update(map_texture=name, map_texture_size=size)
    result["files"][name] = file_info(target)
    return result


def bake_bundle(destination: Path, size: int = 256, minimum_lod: int = 2) -> dict:
    """Dodaje tekstury ogólne do kompletnej paczki bez ponownego pobrania.

    Stare duże pliki są współdzielone przez hardlinki tylko do odczytu; zapis nowych
    indeksów i tekstur odłącza plik przed zmianą.

    Args:
        destination: Katalog opublikowanego miasta.
        size: Bok wypalanej tekstury w pikselach.
        minimum_lod: Pierwszy indeks poziomu przeznaczonego do wypalenia.

    Returns:
        Nowy opublikowany manifest.
    """
    from krakbus.viz.city.bundle import check_coverage, publish_city

    destination = Path(destination)
    manifest = json.loads((destination / "city.json").read_text())
    source = destination / safe_path(manifest["generation"])
    check_coverage(manifest, source)
    # Read-only hardlinks share old large geometry. Only new PNGs and a detached index are written.
    with tempfile.TemporaryDirectory(prefix=".overview-", dir=destination) as temp:
        work = Path(temp) / "bundle"
        shutil.copytree(source, work, copy_function=os.link)
        manifest = copy.deepcopy(manifest)
        manifest.pop("generation", None)
        for number, tile in enumerate(manifest["tiles"]):
            for lod in range(minimum_lod, len(tile["levels"])):
                tile["levels"][lod] = bake_level(work, tile["levels"][lod], size)
            log.info("Mapa ogolna: %d/%d", number + 1, len(manifest["tiles"]))
        manifest["overview_bake"] = {
            "size": size,
            "minimum_lod": minimum_lod,
            "version": 1,
        }
        (work / "city.json").unlink(missing_ok=True)
        (work / "city.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2)
        )
        return publish_city(work, destination)
