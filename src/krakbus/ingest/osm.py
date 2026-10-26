"""Lokalny snapshot OSM: PBF z Geofabrik przyciety do bbox terenu.

Overpass bywa przeciazony i odradza automatyczne uzycie, dlatego czytamy
regionalny PBF lokalnie. Snapshot (GeoJSON + snapshot.json) jest cache'owany
po SHA-256 PBF, bbox i zestawie kluczy.
"""

import json
import logging
import ssl
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from krakbus.viz.export_terrain import sha256

log = logging.getLogger(__name__)
KEYS = ("highway", "leisure", "landuse", "natural", "water", "waterway")
# Zwieksz po zmianie regul w extract_features: stary snapshot w cache jest wtedy odbudowany.
EXTRACT_VERSION = 2


@dataclass(frozen=True)
class Feature:
    """Obiekt OSM z geometrią w długości i szerokości geograficznej.

    Attributes:
        osm_id: Identyfikator `w<id>` dla drogi lub `a<id>` dla obszaru.
        tags: Oryginalne tekstowe tagi obiektu OSM.
        geometry: Geometria Shapely w stopniach EPSG:4326 (lon, lat).
    """

    osm_id: str
    tags: dict[str, str]
    geometry: object


def _header_timestamp(path: Path) -> str | None:
    import osmium

    return (
        osmium.FileProcessor(str(path)).header.get("osmosis_replication_timestamp")
        or None
    )


def _download(url: str, path: Path) -> None:
    import certifi

    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    request = Request(url, headers={"User-Agent": "krakbus-osm/0.1"})
    part = path.with_name(path.name + ".part")
    path.parent.mkdir(parents=True, exist_ok=True)
    log.info("Pobieranie %s", url)
    with (
        urlopen(request, timeout=60, context=context) as response,
        part.open("wb") as dst,
    ):
        while chunk := response.read(1 << 20):
            dst.write(chunk)
    if part.stat().st_size == 0:
        part.unlink()
        raise ValueError(f"pusta odpowiedz serwera: {url}")
    part.replace(path)


def ensure_pbf(
    url: str, path: Path, *, expected_sha256: str | None, refresh: bool = False
) -> dict:
    """Pobiera i sprawdza nowy PBF przed zastapieniem lokalnego snapshotu.

    Args:
        url: Adres źródłowego pliku do pobrania.
        path: Ścieżka odczytywanego lub zapisywanego pliku.
        expected_sha256: Oczekiwana suma SHA-256; None wyłącza porównanie z przypiętą
            sumą.
        refresh: Czy pobrać nową wersję także przy istniejącym lokalnym pliku.

    Returns:
        Metadane `url`, `sha256`, `downloaded_at_utc` i `data_timestamp` (None przy
        braku w nagłówku).

    Raises:
        ValueError: Gdy pobrany plik jest pusty lub jego SHA-256 nie odpowiada
            oczekiwaniu.
    """
    path = Path(path)
    sidecar = path.with_name(path.name + ".meta.json")
    downloading = refresh or not path.exists()
    if downloading:
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent, prefix=".pbf-") as temp:
            candidate = Path(temp) / path.name
            _download(url, candidate)
            digest = sha256(candidate)
            if expected_sha256 and digest != expected_sha256:
                raise ValueError(
                    f"SHA-256 {path} = {digest}, oczekiwano {expected_sha256} (unity_osm.pbf_sha256)"
                )
            timestamp = _header_timestamp(candidate)
            candidate.replace(path)
        downloaded = datetime.now(UTC).isoformat()
    elif sidecar.exists():
        downloaded = json.loads(sidecar.read_text(encoding="utf-8"))[
            "downloaded_at_utc"
        ]
    else:
        downloaded = datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat()
    if not downloading:
        timestamp = _header_timestamp(path)
    digest = sha256(path)
    if expected_sha256 and digest != expected_sha256:
        raise ValueError(
            f"SHA-256 {path} = {digest}, oczekiwano {expected_sha256} (unity_osm.pbf_sha256)"
        )
    meta = {
        "url": url,
        "sha256": digest,
        "downloaded_at_utc": downloaded,
        "data_timestamp": timestamp,
    }
    sidecar.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def extract_features(pbf: Path, bbox_wgs84) -> tuple[list[Feature], str | None]:
    """Obiekty z KEYS przecinajace bbox (lon_min, lat_min, lon_max, lat_max).

    Args:
        pbf: Ścieżka lokalnego pliku OSM PBF.
        bbox_wgs84: Granice (lon_min, lat_min, lon_max, lat_max) w stopniach EPSG:4326.

    Returns:
        Lista obiektów przecinających obszar i znacznik danych; uszkodzone geometrie OSM
        są pomijane i raportowane w logu.
    """
    import osmium
    import shapely

    processor = (
        osmium.FileProcessor(str(pbf))
        .with_locations()
        .with_areas()
        .with_filter(osmium.filter.KeyFilter(*KEYS))
    )
    timestamp = processor.header.get("osmosis_replication_timestamp") or None
    factory = osmium.geom.WKBFactory()
    clip = shapely.box(*bbox_wgs84)
    features, broken = [], 0
    for obj in processor:
        tags = dict(obj.tags)
        try:
            if obj.is_area():
                # Zamknieta droga bez area=yes jest linia, nie powierzchnia; relacja
                # multipolygon z highway (np. area:highway) jest zawsze powierzchnia.
                if obj.from_way() and "highway" in tags and tags.get("area") != "yes":
                    continue
                geom, osm_id = factory.create_multipolygon(obj), f"a{obj.id}"
            elif obj.is_way() and "highway" in tags and tags.get("area") != "yes":
                geom, osm_id = factory.create_linestring(obj), f"w{obj.id}"
            else:
                continue
        except osmium.InvalidLocationError, RuntimeError:
            broken += 1
            continue
        geometry = shapely.from_wkb(
            bytes.fromhex(geom) if isinstance(geom, str) else geom
        )
        if shapely.intersects(geometry, clip):
            features.append(Feature(osm_id, tags, geometry))
    if broken:
        log.info("Pominieto %d obiektow OSM bez poprawnej geometrii", broken)
    return features, timestamp


def _bbox_wgs84(bbox_2180) -> list[float]:
    from rasterio.warp import transform_bounds

    return list(transform_bounds("EPSG:2180", "EPSG:4326", *bbox_2180, densify_pts=21))


def load_snapshot(
    pbf_meta: dict, bbox_2180, snapshot_dir: Path
) -> tuple[list[Feature], dict]:
    """Czyta snapshot z cache albo wycina go z PBF (pbf_meta["path"]).

    Args:
        pbf_meta: Metadane PBF: `path`, `sha256`, `url`, `downloaded_at_utc` i
            opcjonalnie `data_timestamp`.
        bbox_2180: Granice (xmin, ymin, xmax, ymax) w metrach EPSG:2180, x na wschód, y
            na północ.
        snapshot_dir: Katalog plików `snapshot.json` i `features.geojson` pamięci
            podręcznej.

    Returns:
        Obiekty i metadane zweryfikowanego cache lub nowego wycinka; niezgodność
        tożsamości albo sumy powoduje odbudowę.
    """
    import shapely

    snapshot_dir = Path(snapshot_dir)
    meta_path, data_path = (
        snapshot_dir / "snapshot.json",
        snapshot_dir / "features.geojson",
    )
    identity = {
        "pbf_sha256": pbf_meta["sha256"],
        "bbox_2180": list(bbox_2180),
        "keys": list(KEYS),
        "extract_version": EXTRACT_VERSION,
    }
    if meta_path.exists() and data_path.exists():
        snap = json.loads(meta_path.read_text(encoding="utf-8"))
        if all(snap.get(k) == v for k, v in identity.items()) and snap.get(
            "features_sha256"
        ) == sha256(data_path):
            collection = json.loads(data_path.read_text(encoding="utf-8"))
            features = [
                Feature(
                    f["properties"]["osm_id"],
                    f["properties"]["tags"],
                    shapely.from_geojson(json.dumps(f["geometry"])),
                )
                for f in collection["features"]
            ]
            return features, snap
    bbox_wgs84 = _bbox_wgs84(bbox_2180)
    features, timestamp = extract_features(Path(pbf_meta["path"]), bbox_wgs84)
    collection = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"osm_id": f.osm_id, "tags": f.tags},
                "geometry": json.loads(shapely.to_geojson(f.geometry)),
            }
            for f in features
        ],
    }
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    data_path.write_text(json.dumps(collection, ensure_ascii=False), encoding="utf-8")
    snap = identity | {
        "url": pbf_meta["url"],
        "data_timestamp": timestamp or pbf_meta.get("data_timestamp"),
        "downloaded_at_utc": pbf_meta["downloaded_at_utc"],
        "bbox_wgs84": bbox_wgs84,
        "feature_count": len(features),
        "features_sha256": sha256(data_path),
    }
    meta_path.write_text(
        json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    log.info(
        "Snapshot OSM %s: %d obiektow, dane z %s",
        snapshot_dir,
        len(features),
        snap["data_timestamp"],
    )
    return features, snap
