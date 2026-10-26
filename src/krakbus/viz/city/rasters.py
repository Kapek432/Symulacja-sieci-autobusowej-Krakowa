"""Bounded source batches and raster export onto the shared local lattice."""

import hashlib
import json
import logging
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack
from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.transform import from_bounds, from_origin
from rasterio.warp import Resampling, reproject

from krakbus.ingest.geoportal import Settings, fetch_area
from krakbus.viz.export_terrain import LOCAL_CRS, sha256

log = logging.getLogger(__name__)


def file_info(path: Path) -> dict:
    """Zwraca skrót i rozmiar pliku paczki.

    Args:
        path: Plik wejściowy.

    Returns:
        Słownik sha256 oraz bytes.
    """
    return {"sha256": sha256(path), "bytes": path.stat().st_size}


def prepare_sources(plan: dict, settings: dict) -> dict:
    """Pobiera ograniczone partie rastrów dla planowanych kafelków.

    Args:
        plan: Plan kafelków z source_bbox w EPSG:2180.
        settings: Ustawienia Geoportalu, cache, rozdzielczości i współbieżności.

    Returns:
        Słownik id kafelka -> ścieżki źródeł nmt/ortho.

    Raises:
        ValueError: Nie udało się pobrać wszystkich partii; szczegóły są w errors.json.
    """
    cfg = dict(settings["geoportal"])
    cfg["output_dir"] = Path(settings["source_dir"])
    cfg["layers"] = {
        k: v | {"resolution_m": settings["source_resolution_m"][k]}
        for k, v in cfg["layers"].items()
    }
    cfg["tile_size_m"], cfg["max_tiles"] = 2000, 16
    cfg["timeout_s"] = settings.get("source_timeout_s", cfg["timeout_s"])
    cfg["attempts"] = settings.get("source_attempts", cfg["attempts"])
    source_settings = Settings(**cfg)

    def fetch(tile):
        identity = json.dumps([tile["source_bbox"], cfg["layers"]], sort_keys=True)
        token = hashlib.sha256(identity.encode()).hexdigest()[:16]
        out = Path(settings["source_dir"]) / "sources" / f"{tile['id']}_{token}"
        paths = fetch_area(
            source_settings, tuple(tile["source_bbox"]), ["nmt", "ortho"], out
        )
        return tile["id"], {
            layer: [str(p) for p in paths if p.name.startswith(layer)]
            for layer in ("nmt", "ortho")
        }

    result, errors = {}, {}
    with ThreadPoolExecutor(max_workers=settings.get("download_workers", 1)) as pool:
        futures = {pool.submit(fetch, t): t["id"] for t in plan["tiles"]}
        for future in as_completed(futures):
            try:
                name, entry = future.result()
                result[name] = entry
            except (OSError, RuntimeError, ValueError) as exc:
                errors[futures[future]] = str(exc)
            log.info(
                "Zrodla miasta: %d/%d, bledy %d",
                len(result) + len(errors),
                len(futures),
                len(errors),
            )
    target = Path(settings["source_dir"])
    target.mkdir(parents=True, exist_ok=True)
    (target / "sources.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (target / "errors.json").write_text(json.dumps(errors, indent=2), encoding="utf-8")
    if errors:
        raise ValueError(
            f"Niepobrane kafelki: {len(errors)}; szczegoly w {target / 'errors.json'}"
        )
    return result


def _source(paths: list[str]):
    with ExitStack() as stack:
        datasets = [stack.enter_context(rasterio.open(p)) for p in paths]
        pixels = sum(d.width * d.height for d in datasets)
        if pixels > 16_000_000:
            raise ValueError("Partia rastra przekracza 16 mln pikseli")
        if len({str(d.crs) for d in datasets}) != 1:
            raise ValueError("Niezgodne CRS zrodel")
        a, affine = merge(datasets, dtype="float32", nodata=np.nan)
        return a, affine, datasets[0].crs


def export_raster_tile(tile: dict, sources: dict, settings: dict, out: Path) -> dict:
    """Eksportuje zagnieżdżone siatki wysokości i tekstury kafelka.

    Węzły najdrobniejszego poziomu są próbkowane raz, a grubsze poziomy biorą wspólny
    podzbiór. Maski zachowują braki źródeł zamiast wypełniać je zerową wysokością.

    Args:
        tile: Kafelek z id i lokalnym rect w metrach.
        sources: Ścieżki GeoTIFF-ów nmt i ortho.
        settings: Poziomy siatek/tekstur i pionowy origin.
        out: Katalog roboczy generacji.

    Returns:
        Metadane kafelka z fingerprintem źródeł i plikami wszystkich LOD.
    """
    out = Path(out)
    dest = out / tile["id"]
    dest.mkdir(parents=True, exist_ok=True)
    identity = hashlib.sha256(
        json.dumps(
            [
                tile,
                settings["levels"],
                settings["height_origin_m"],
                {p: sha256(Path(p)) for paths in sources.values() for p in paths},
            ],
            sort_keys=True,
        ).encode()
    ).hexdigest()
    metadata = dest / "raster.json"
    if metadata.exists():
        saved = json.loads(metadata.read_text())
        if saved.get("identity") == identity and all(
            (out / name).is_file() and file_info(out / name) == info
            for level in saved["levels"]
            for name, info in level["files"].items()
        ):
            return saved
    height_src, haff, hcrs = _source(sources["nmt"])
    rgb_src, raff, rcrs = _source(sources["ortho"])
    x0, z0, x1, z1 = tile["rect"]
    fine_n = settings["levels"][0]["grid_size"]
    dx, dz = (x1 - x0) / (fine_n - 1), (z1 - z0) / (fine_n - 1)
    affine = from_origin(x0 - dx / 2, z1 + dz / 2, dx, dz)
    height = np.full((fine_n, fine_n), np.nan, "float32")
    reproject(
        height_src[0],
        height,
        src_transform=haff,
        src_crs=hcrs,
        dst_transform=affine,
        dst_crs=LOCAL_CRS,
        src_nodata=np.nan,
        dst_nodata=np.nan,
        resampling=Resampling.bilinear,
    )
    # Raster ma pierwszy wiersz na północy; lokalne tablice Unity rosną ku północy.
    height = np.flipud(height)
    levels = []
    for number, spec in enumerate(settings["levels"]):
        n, t = spec["grid_size"], spec["texture_size"]
        # Odstęp w indeksach zachowuje identyczne węzły między poziomami LOD.
        stride = (fine_n - 1) // (n - 1)
        step_x, step_z = (x1 - x0) / (n - 1), (z1 - z0) / (n - 1)
        node_affine = from_origin(x0 - step_x / 2, z1 + step_z / 2, step_x, step_z)
        mask = np.ones((n, n), dtype=bool)
        for data, src_affine, src_crs in [
            (height_src, haff, hcrs),
            (rgb_src, raff, rcrs),
        ]:
            coverage = np.zeros((n, n), dtype="float32")
            reproject(
                np.isfinite(data).all(axis=0).astype("float32"),
                coverage,
                src_transform=src_affine,
                src_crs=src_crs,
                dst_transform=node_affine,
                dst_crs=LOCAL_CRS,
                dst_nodata=-1,
                resampling=Resampling.min,
            )
            mask &= np.flipud(coverage) == 1
        h = np.nan_to_num(height[::stride, ::stride]).astype("<f4")
        mask &= np.isfinite(height[::stride, ::stride])
        tex = np.zeros((4, t, t), dtype="uint8")
        tex_affine = from_bounds(x0, z0, x1, z1, t, t)
        for band in range(3):
            values = np.zeros((t, t), "float32")
            reproject(
                rgb_src[band],
                values,
                src_transform=raff,
                src_crs=rcrs,
                dst_transform=tex_affine,
                dst_crs=LOCAL_CRS,
                src_nodata=np.nan,
                dst_nodata=0,
                resampling=Resampling.average,
            )
            tex[band] = np.clip(values, 0, 255).round().astype("uint8")
        reproject(
            np.isfinite(rgb_src).all(axis=0).astype("uint8") * 255,
            tex[3],
            src_transform=raff,
            src_crs=rcrs,
            dst_transform=tex_affine,
            dst_crs=LOCAL_CRS,
            dst_nodata=0,
            resampling=Resampling.min,
        )
        stem = f"L{number}"
        h.tofile(dest / f"{stem}.f32")
        mask.astype("uint8").tofile(dest / f"{stem}.mask")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", rasterio.errors.NotGeoreferencedWarning)
            with rasterio.open(
                dest / f"{stem}.png",
                "w",
                driver="PNG",
                width=t,
                height=t,
                count=4,
                dtype="uint8",
            ) as png:
                png.write(tex)
        entry = {
            key: f"{tile['id']}/{stem}.{ext}"
            for key, ext in [("heights", "f32"), ("mask", "mask"), ("texture", "png")]
        }
        entry["files"] = {name: file_info(out / name) for name in entry.values()}
        entry["valid_fraction"] = float(mask.mean())
        levels.append(entry)
    saved = tile | {"identity": identity, "levels": levels}
    metadata.write_text(json.dumps(saved, indent=2), encoding="utf-8")
    return saved
