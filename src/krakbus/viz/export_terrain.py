"""Reproject Geoportal rasters into the exact local coordinates of the Unity replay.

Heights are absolute metres, float32 LE, south row first. A separate byte mask
preserves NoData. PNG rows are north first (normal image/Unity LoadImage order).
"""

import argparse
import hashlib
import json
import logging
import math
import warnings
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.logger import setup_logging
from krakbus.viz.geo import EARTH_R, ORIGIN_LAT, ORIGIN_LON

log = logging.getLogger(__name__)
LOCAL_CRS = (
    f"+proj=eqc +lat_ts={ORIGIN_LAT} +lon_0={ORIGIN_LON} "
    f"+y_0={-EARTH_R * math.radians(ORIGIN_LAT)} +R={EARTH_R} +units=m +no_defs"
)


def sha256(path: Path) -> str:
    """Oblicza SHA-256 zawartości pliku.

    Args:
        path: Plik wejściowy.

    Returns:
        Szesnastkowy skrót zawartości.
    """
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _mosaic(paths, bbox, *, height):
    import rasterio
    from rasterio.merge import merge

    if not paths:
        raise ValueError(
            f"Brak plikow {'nmt' if height else 'ortho'}_*.tif; uruchom fetch-geoportal"
        )
    with ExitStack() as stack:
        datasets = [stack.enter_context(rasterio.open(p)) for p in paths]
        for ds in datasets:
            if ds.crs != rasterio.CRS.from_epsg(2180):
                raise ValueError(f"{ds.name}: wymagany CRS EPSG:2180")
            if ds.count < (1 if height else 3):
                raise ValueError(f"{ds.name}: nieprawidlowa liczba kanalow")
            if not height and any(t != "uint8" for t in ds.dtypes[:3]):
                raise ValueError(f"{ds.name}: ortofotomapa wymaga RGB uint8")
        # Bound memory even if a directory accidentally contains a much larger mosaic.
        res = datasets[0].res
        pixels = math.ceil((bbox[2] - bbox[0]) / res[0]) * math.ceil(
            (bbox[3] - bbox[1]) / res[1]
        )
        if pixels > 16_000_000:
            raise ValueError(
                "Obszar zrodlowy przekracza 16 mln pikseli; podziel go na wycinki"
            )
        data, affine = merge(
            datasets,
            bounds=bbox,
            indexes=[1] if height else [1, 2, 3],
            dtype="float32",
            nodata=np.nan,
        )
        # merge honours source masks; true black RGB remains valid (NaN is NoData).
    return data, affine


def export_terrain(
    input_dir: Path,
    out: Path,
    *,
    bbox,
    grid_size: int,
    texture_size: int,
    height_origin_m: float,
) -> dict:
    """Publikuje lokalne siatki NMT i teksturę ortofotomapy.

    Wysokości i maski opisują węzły, a tekstura pokrywa komórki rastra. Publikacja
    manifestu następuje po zapisaniu plików generacji.

    Args:
        input_dir: Katalog pobranych GeoTIFF-ów nmt_* i ortho_*.
        out: Katalog paczki wynikowej.
        bbox: Granice [xmin, ymin, xmax, ymax] w EPSG:2180.
        grid_size: Liczba węzłów jednej osi kwadratowej siatki.
        texture_size: Liczba pikseli jednej osi tekstury.
        height_origin_m: Wysokość odniesienia odejmowana od NMT, w metrach.

    Returns:
        Manifest z odniesieniem pionowym, maską NoData i SHA opublikowanych plików.

    Raises:
        ValueError: Rozmiary, granice, wysokości lub pokrycie źródeł są niepoprawne.
    """
    import rasterio
    from rasterio.transform import from_bounds, from_origin
    from rasterio.warp import Resampling, reproject, transform, transform_bounds

    if not isinstance(grid_size, int) or not 3 <= grid_size <= 2049:
        raise ValueError("grid_size musi byc liczba calkowita 3..2049")
    if not isinstance(texture_size, int) or not 16 <= texture_size <= 4096:
        raise ValueError("texture_size musi byc liczba calkowita 16..4096")
    if (
        len(bbox) != 4
        or not all(math.isfinite(v) for v in bbox)
        or bbox[0] >= bbox[2]
        or bbox[1] >= bbox[3]
    ):
        raise ValueError("bbox wymaga skonczonych xmin < xmax, ymin < ymax")
    if not math.isfinite(height_origin_m):
        raise ValueError("height_origin_m musi byc skonczone")
    input_dir, out = Path(input_dir), Path(out)
    nmt_paths = sorted(input_dir.glob("nmt_*.tif"))
    rgb_paths = sorted(input_dir.glob("ortho_*.tif"))
    nmt, src_nmt = _mosaic(nmt_paths, bbox, height=True)
    rgb, src_rgb = _mosaic(rgb_paths, bbox, height=False)
    x0, z0, x1, z1 = transform_bounds("EPSG:2180", LOCAL_CRS, *bbox, densify_pts=21)
    dx, dz = (x1 - x0) / (grid_size - 1), (z1 - z0) / (grid_size - 1)
    # Pixel centres here are the mesh vertices, including both outer boundaries.
    node_transform = from_origin(x0 - dx / 2, z1 + dz / 2, dx, dz)
    heights = np.full((grid_size, grid_size), np.nan, dtype="float32")
    reproject(
        nmt[0],
        heights,
        src_transform=src_nmt,
        src_crs="EPSG:2180",
        dst_transform=node_transform,
        dst_crs=LOCAL_CRS,
        src_nodata=np.nan,
        dst_nodata=np.nan,
        resampling=Resampling.bilinear,
    )
    # 0 is meaningful missing coverage, so it must NOT also be GDAL NoData.
    # min considers every source pixel in a node footprint. Four such footprints
    # cover each mesh cell, preserving holes even when smaller than mesh spacing.
    coverage = np.full_like(heights, -1, dtype="float32")
    reproject(
        np.isfinite(nmt[0]).astype("float32"),
        coverage,
        src_transform=src_nmt,
        src_crs="EPSG:2180",
        dst_transform=node_transform,
        dst_crs=LOCAL_CRS,
        src_nodata=-1,
        dst_nodata=-1,
        resampling=Resampling.min,
    )
    valid = np.isfinite(heights) & (coverage == 1)
    if not valid.any():
        raise ValueError("Brak poprawnych wysokosci NMT w wybranym obszarze")

    tex_transform = from_bounds(x0, z0, x1, z1, texture_size, texture_size)
    texture = np.zeros((4, texture_size, texture_size), dtype="uint8")
    for c in range(3):
        colors = np.full((texture_size, texture_size), np.nan, dtype="float32")
        reproject(
            rgb[c],
            colors,
            src_transform=src_rgb,
            src_crs="EPSG:2180",
            dst_transform=tex_transform,
            dst_crs=LOCAL_CRS,
            src_nodata=np.nan,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )
        texture[c] = np.clip(np.nan_to_num(colors), 0, 255).round().astype("uint8")
    reproject(
        np.isfinite(rgb).all(axis=0).astype("uint8") * 255,
        texture[3],
        src_transform=src_rgb,
        src_crs="EPSG:2180",
        dst_transform=tex_transform,
        dst_crs=LOCAL_CRS,
        dst_nodata=0,
        resampling=Resampling.nearest,
    )
    # Missing ortho must not be mistaken for a real black surface: cut the mesh there too.
    rgb_at_nodes = np.full_like(coverage, -1)
    reproject(
        np.isfinite(rgb).all(axis=0).astype("float32"),
        rgb_at_nodes,
        src_transform=src_rgb,
        src_crs="EPSG:2180",
        dst_transform=node_transform,
        dst_crs=LOCAL_CRS,
        src_nodata=-1,
        dst_nodata=-1,
        resampling=Resampling.min,
    )
    valid &= rgb_at_nodes == 1
    if not valid.any():
        raise ValueError("Brak wspolnego pokrycia NMT i ortofotomapy")
    heights = np.flipud(np.where(valid, heights, 0)).astype("<f4")
    valid = np.flipud(valid).astype("uint8")

    sources = []
    for path in nmt_paths + rgb_paths:
        entry = {"file": path.name, "sha256": sha256(path)}
        sidecar = path.with_suffix(".json")
        if sidecar.exists():
            entry["download_metadata"] = json.loads(sidecar.read_text(encoding="utf-8"))
        sources.append(entry)
    points = []
    indices = np.argwhere(valid)
    for fx, fz in ((0.25, 0.25), (0.75, 0.5), (0.5, 0.75)):
        row, col = indices[
            np.argmin(
                (indices[:, 0] - fz * (grid_size - 1)) ** 2
                + (indices[:, 1] - fx * (grid_size - 1)) ** 2
            )
        ]
        x, z = x0 + col * dx, z0 + row * dz
        e, n = transform(LOCAL_CRS, "EPSG:2180", [x], [z])
        rx, rz = transform("EPSG:2180", LOCAL_CRS, e, n)
        lon, lat = transform("EPSG:2180", "EPSG:4326", e, n)
        points.append(
            {
                "x": float(x),
                "z": float(z),
                "easting": e[0],
                "northing": n[0],
                "lat": lat[0],
                "lon": lon[0],
                "height_m": float(heights[row, col]),
                "roundtrip_error_m": math.hypot(rx[0] - x, rz[0] - z),
            }
        )

    identity = json.dumps(
        [sources, list(bbox), grid_size, texture_size, height_origin_m], sort_keys=True
    )
    content_hash = hashlib.sha256(identity.encode())
    for array in (heights, valid, texture):
        content_hash.update(array.tobytes())
    generation = content_hash.hexdigest()[:16]
    prefix = f"terrain_{generation}"
    manifest = {
        "schema_version": 1,
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
        "source_crs": "EPSG:2180",
        "local_crs": LOCAL_CRS,
        "source_bbox": list(bbox),
        "vertical_datum": "PL-EVRF2007-NH",
        "height_origin_m": height_origin_m,
        "x_min": x0,
        "z_min": z0,
        "x_max": x1,
        "z_max": z1,
        "grid_size": grid_size,
        "heights_file": f"{prefix}.f32",
        "valid_file": f"{prefix}.mask",
        "texture_file": f"{prefix}.png",
        "valid_fraction": float(valid.mean()),
        "sources": sources,
        "control_points": points,
        "created_at_utc": datetime.now(UTC).isoformat(),
    }
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out, prefix=".staging-") as temp:
        stage = Path(temp)
        heights.tofile(stage / manifest["heights_file"])
        valid.tofile(stage / manifest["valid_file"])
        # PNG is a plain Unity texture. Its georeference is in terrain.json,
        # not a GDAL .aux.xml file that Unity would ignore.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", rasterio.errors.NotGeoreferencedWarning)
            with rasterio.open(
                stage / manifest["texture_file"],
                "w",
                driver="PNG",
                width=texture_size,
                height=texture_size,
                count=4,
                dtype="uint8",
            ) as png:
                png.write(texture)
        manifest["files_sha256"] = {
            manifest[k]: sha256(stage / manifest[k])
            for k in ("heights_file", "valid_file", "texture_file")
        }
        (stage / "terrain.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        for key in ("heights_file", "valid_file", "texture_file"):
            (stage / manifest[key]).replace(out / manifest[key])
        (stage / "terrain.json").replace(out / "terrain.json")
    log.info(
        "Eksport terenu %s: %sx%s, %.1f%% poprawnych wezlow",
        out,
        grid_size,
        grid_size,
        valid.mean() * 100,
    )
    return manifest


def main():
    """Uruchamia CLI export terrain."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    setup_logging()
    settings = yaml.safe_load(args.config.read_text(encoding="utf-8"))["unity_terrain"]
    try:
        export_terrain(
            args.input or Path(settings["input_dir"]),
            args.out or Path(settings["output_dir"]),
            bbox=settings["bbox"],
            grid_size=settings["grid_size"],
            texture_size=settings["texture_size"],
            height_origin_m=settings["height_origin_m"],
        )
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(1, f"export-terrain: {exc}\n")


if __name__ == "__main__":
    main()
