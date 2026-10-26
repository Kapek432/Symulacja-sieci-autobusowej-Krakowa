"""Budynki 3D LoD1 GUGiK (CityGML 2.0, EPSG:2180 + EVRF2007-NH) dla Unity.

Archiwum powiatu (zip z arkuszami GML) czytamy bezposrednio, bez rozpakowania
ok. 570 MB. Bryla LoD1 to plaski graniastoslup: obrys na wysokosci podstawy i dach
na wysokosci zmierzonej, obie bezwzgledne w tym samym ukladzie co NMT.
"""

import json
import logging
import re
import zipfile
import zlib
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from krakbus.ingest.osm import _download
from krakbus.viz.export_terrain import sha256

log = logging.getLogger(__name__)
GML = "{http://www.opengis.net/gml}"
BLDG = "{http://www.opengis.net/citygml/building/2.0}"
_CORNER = re.compile(r"<gml:(lower|upper)Corner>([^<]+)</gml:")


@dataclass(frozen=True)
class Building:
    """Bryła LoD1 o płaskiej podstawie i dachu, odczytana z CityGML.

    Attributes:
        building_id: Identyfikator GML bez prefiksu `ID-`.
        footprint: Geometria obrysu w metrach EPSG:2180 (wschód, północ).
        base_m: Bezwzględna wysokość podstawy w metrach EVRF2007-NH.
        top_m: Bezwzględna wysokość dachu w metrach EVRF2007-NH.
        measured_height_m: Wysokość `measuredHeight` w metrach lub None przy braku
            pomiaru.
    """

    building_id: str
    footprint: object
    base_m: float
    top_m: float
    measured_height_m: float | None


def ensure_zip(
    url: str, path: Path, *, expected_sha256: str | None, refresh: bool = False
) -> dict:
    """Pobiera archiwum, jesli go brak, i zapisuje sidecar z URL, SHA-256 i czasem.

    Args:
        url: Adres źródłowego pliku do pobrania.
        path: Ścieżka odczytywanego lub zapisywanego pliku.
        expected_sha256: Oczekiwana suma SHA-256; None wyłącza porównanie z przypiętą
            sumą.
        refresh: Czy pobrać nową wersję także przy istniejącym lokalnym pliku.

    Returns:
        Metadane `url`, `sha256`, `bytes`, `downloaded_at_utc`; aktualizacja zastępuje
        plik dopiero po walidacji ZIP i XML.

    Raises:
        ValueError: Gdy suma, struktura ZIP, CRC lub XML arkuszy nie przejdą kontroli.
    """
    path = Path(path)
    sidecar = path.with_name(path.name + ".meta.json")
    if refresh or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent, prefix=".lod1-") as temp:
            candidate = Path(temp) / path.name
            _download(url, candidate)
            _check_sha(candidate, expected_sha256)
            _validate_zip(candidate)
            candidate.replace(path)
        downloaded = datetime.now(UTC).isoformat()
    elif sidecar.exists():
        downloaded = json.loads(sidecar.read_text(encoding="utf-8"))[
            "downloaded_at_utc"
        ]
    else:
        downloaded = datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat()
    meta = {
        "url": url,
        "sha256": _check_sha(path, expected_sha256),
        "bytes": path.stat().st_size,
        "downloaded_at_utc": downloaded,
    }
    sidecar.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def _validate_zip(path: Path) -> None:
    """Sprawdza CRC i XML arkuszy CityGML przed podmiana dzialajacego cache."""
    try:
        with zipfile.ZipFile(path) as archive:
            broken = archive.testzip()
            if broken is not None:
                raise ValueError(f"LoD1: niezgodne CRC pliku {broken}")
            sheets = [
                i
                for i in archive.infolist()
                if not i.is_dir() and i.filename.lower().endswith(".gml")
            ]
            if not sheets:
                raise ValueError("LoD1: archiwum nie zawiera arkuszy GML")
            for sheet in sheets:
                with archive.open(sheet) as stream:
                    events = ET.iterparse(stream, events=("start", "end"))
                    _, root = next(events)
                    if root.tag != "{http://www.opengis.net/citygml/2.0}CityModel":
                        raise ValueError(f"LoD1: {sheet.filename} nie jest CityGML 2.0")
                    for event, element in events:
                        if event == "end":
                            element.clear()
    except (
        zipfile.BadZipFile,
        ET.ParseError,
        RuntimeError,
        NotImplementedError,
        EOFError,
        zlib.error,
    ) as exc:
        raise ValueError(f"LoD1: nieprawidlowe archiwum lub arkusz GML: {exc}") from exc


def _check_sha(path: Path, expected: str | None) -> str:
    digest = sha256(path)
    if expected and digest != expected:
        raise ValueError(
            f"SHA-256 {path} = {digest}, oczekiwano {expected} (unity_buildings.zip_sha256)"
        )
    return digest


def _envelope(head: str):
    corners = dict(_CORNER.findall(head))
    if set(corners) != {"lower", "upper"}:
        return None
    lo, hi = (list(map(float, corners[k].split())) for k in ("lower", "upper"))
    return lo[0], lo[1], hi[0], hi[1]


def _parse_building(el) -> Building:
    import shapely

    bid = el.get(GML + "id", "?")
    rings = []
    for poly in el.iter(GML + "Polygon"):
        parts = []
        for pos in poly.iter(GML + "posList"):
            values = list(map(float, pos.text.split()))
            parts.append(list(zip(values[0::3], values[1::3], values[2::3])))
        rings.append(parts)
    heights = {round(z, 3) for parts in rings for ring in parts for *_, z in ring}
    if len(heights) != 2:
        raise ValueError(
            f"{bid}: oczekiwano podstawy i dachu, wysokosci {sorted(heights)}"
        )
    base, top = min(heights), max(heights)
    footprints = [
        shapely.Polygon(
            [(x, y) for x, y, _ in parts[0]],
            [[(x, y) for x, y, _ in r] for r in parts[1:]],
        )
        for parts in rings
        if all(round(z, 3) == base for ring in parts for *_, z in ring)
    ]
    footprint = shapely.make_valid(shapely.union_all(footprints))
    measured = el.find(BLDG + "measuredHeight")
    return Building(
        building_id=bid.removeprefix("ID-"),
        footprint=footprint,
        base_m=base,
        top_m=top,
        measured_height_m=float(measured.text) if measured is not None else None,
    )


def read_buildings(zip_path: Path, bbox_2180) -> tuple[list[Building], dict]:
    """Budynki, ktorych obrys lezy w calosci w bbox (xmin, ymin, xmax, ymax).

    Args:
        zip_path: Archiwum ZIP LoD1 lub katalog rozpakowanych arkuszy GML.
        bbox_2180: Granice (xmin, ymin, xmax, ymax) w metrach EPSG:2180, x na wschód, y
            na północ.

    Returns:
        Lista budynków w całości w obszarze oraz statystyki arkuszy i odrzuconych
        obiektów brzegowych; duplikaty identyfikatorów są pomijane.

    Raises:
        ValueError: Gdy bryła nie ma dokładnie dwóch poziomów wysokości podstawy i
            dachu.
    """
    import shapely

    clip = shapely.box(*bbox_2180)
    buildings, sheets, crossing, seen = [], [], 0, set()
    source = Path(zip_path)
    unpacked = source.is_dir()
    with nullcontext(None) if unpacked else zipfile.ZipFile(source) as archive:
        names = (
            [p.name for p in source.glob("*.gml")] if unpacked else archive.namelist()
        )

        def open_sheet(name):
            return (source / name).open("rb") if unpacked else archive.open(name)

        for name in sorted(n for n in names if n.lower().endswith(".gml")):
            with open_sheet(name) as f:
                env = _envelope(f.read(8192).decode("utf-8", errors="replace"))
            if env is not None and not shapely.box(*env).intersects(clip):
                continue
            sheets.append(name)
            with open_sheet(name) as f:
                for _, el in ET.iterparse(f):
                    if el.tag != BLDG + "Building":
                        continue
                    b = _parse_building(el)
                    el.clear()
                    if b.building_id in seen:
                        continue
                    seen.add(b.building_id)
                    if clip.covers(b.footprint):
                        buildings.append(b)
                    elif clip.intersects(b.footprint):
                        crossing += 1
    log.info(
        "LoD1 %s: %d budynkow w obszarze, %d na krawedzi pominietych (%s)",
        zip_path,
        len(buildings),
        crossing,
        ", ".join(sheets),
    )
    return buildings, {
        "sheets": sheets,
        "in_bbox": len(buildings),
        "crossing_bbox_edge": crossing,
    }
