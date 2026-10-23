"""Budynki LoD1 GUGiK: odczyt CityGML prosto z archiwum zip i wybor obszaru."""

import json
import zipfile

import pytest

shapely = pytest.importorskip("shapely", reason="uv run --group geodata pytest")

from krakbus.ingest import lod1

HEADER = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<CityModel xmlns="http://www.opengis.net/citygml/2.0" '
    'xmlns:gml="http://www.opengis.net/gml" '
    'xmlns:bldg="http://www.opengis.net/citygml/building/2.0" '
    'xmlns:gen="http://www.opengis.net/citygml/generics/2.0">\n'
    '<gml:boundedBy><gml:Envelope srsDimension="3">'
    "<gml:lowerCorner>{lo}</gml:lowerCorner><gml:upperCorner>{hi}</gml:upperCorner>"
    "</gml:Envelope></gml:boundedBy>\n"
)


def ring(coords, z):
    pts = list(coords) + [coords[0]]
    return " ".join(f"{x} {y} {z}" for x, y in pts)


def polygon(exterior, z, holes=()):
    inner = "".join(
        f"<gml:interior><gml:LinearRing><gml:posList>{ring(h, z)}</gml:posList>"
        "</gml:LinearRing></gml:interior>"
        for h in holes
    )
    return (
        "<gml:surfaceMember><gml:Polygon><gml:exterior><gml:LinearRing><gml:posList>"
        f"{ring(exterior, z)}</gml:posList></gml:LinearRing></gml:exterior>{inner}"
        "</gml:Polygon></gml:surfaceMember>"
    )


def building(bid, exterior, base, top, holes=()):
    """Bryla LoD1 jak w GUGiK: podstawa, dach i sciany jako osobne wielokaty."""
    walls = "".join(
        "<gml:surfaceMember><gml:Polygon><gml:exterior><gml:LinearRing><gml:posList>"
        f"{a[0]} {a[1]} {base} {b[0]} {b[1]} {base} {b[0]} {b[1]} {top} "
        f"{a[0]} {a[1]} {top} {a[0]} {a[1]} {base}"
        "</gml:posList></gml:LinearRing></gml:exterior></gml:Polygon></gml:surfaceMember>"
        for a, b in zip(exterior, exterior[1:] + exterior[:1])
    )
    return (
        f'<cityObjectMember><bldg:Building gml:id="ID-{bid}">'
        f'<gen:stringAttribute name="buildingId"><gen:value>{bid}</gen:value></gen:stringAttribute>'
        f'<bldg:measuredHeight uom="meter">{top - base}</bldg:measuredHeight>'
        "<bldg:lod1Solid><gml:Solid><gml:exterior><gml:CompositeSurface>"
        f"{polygon(exterior, base, holes)}{polygon(exterior, top, holes)}{walls}"
        "</gml:CompositeSurface></gml:exterior></gml:Solid></bldg:lod1Solid>"
        "</bldg:Building></cityObjectMember>"
    )


def sheet(buildings, lo, hi):
    return HEADER.format(lo=lo, hi=hi) + "".join(buildings) + "</CityModel>"


def square(x, y, size):
    return [(x, y), (x + size, y), (x + size, y + size), (x, y + size)]


@pytest.fixture
def archive(tmp_path):
    path = tmp_path / "1261.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "1261_A.gml",
            sheet(
                [
                    building(
                        "in",
                        square(100, 100, 20),
                        200.0,
                        215.5,
                        holes=[square(105, 105, 5)],
                    ),
                    building("edge", square(190, 150, 20), 201.0, 210.0),
                    building("out", square(400, 400, 10), 202.0, 206.0),
                ],
                "100 100 200",
                "410 410 215.5",
            ),
        )
        # Arkusz poza obszarem nie jest w ogole czytany.
        z.writestr(
            "1261_B.gml",
            sheet(
                [building("far", square(5000, 5000, 5), 1, 2)],
                "5000 5000 1",
                "5005 5005 2",
            ),
        )
        z.writestr("readme.txt", "nie GML")
    return path


def test_reads_buildings_inside_bbox(archive):
    buildings, stats = lod1.read_buildings(archive, (90, 90, 200, 200))
    assert [b.building_id for b in buildings] == ["in"]
    b = buildings[0]
    assert (b.base_m, b.top_m, b.measured_height_m) == (200.0, 215.5, 15.5)
    assert b.footprint.area == pytest.approx(400 - 25)
    assert len(b.footprint.interiors) == 1
    assert stats == {"sheets": ["1261_A.gml"], "in_bbox": 1, "crossing_bbox_edge": 1}


def test_bbox_without_sheets_gives_nothing(archive):
    buildings, stats = lod1.read_buildings(archive, (0, 0, 10, 10))
    assert buildings == [] and stats["sheets"] == []


def test_building_without_two_heights_is_rejected(tmp_path):
    bad = building("bad", square(0, 0, 10), 200.0, 200.0)
    path = tmp_path / "bad.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("1261_C.gml", sheet([bad], "0 0 200", "10 10 200"))
    with pytest.raises(ValueError, match="bad"):
        lod1.read_buildings(path, (-1, -1, 11, 11))


def test_ensure_zip_checks_sha_and_writes_sidecar(tmp_path, monkeypatch):
    def fake_download(url, path):
        path.write_bytes(b"zip-bytes")

    monkeypatch.setattr(lod1, "_download", fake_download)
    path = tmp_path / "lod1" / "1261.zip"
    meta = lod1.ensure_zip("https://example/1261.zip", path, expected_sha256=None)
    assert path.read_bytes() == b"zip-bytes"
    assert meta["url"] == "https://example/1261.zip" and len(meta["sha256"]) == 64
    sidecar = json.loads(
        (path.parent / "1261.zip.meta.json").read_text(encoding="utf-8")
    )
    assert sidecar == meta
    # Drugi raz bez pobierania: czas pobrania z sidecara.
    monkeypatch.setattr(
        lod1, "_download", lambda *a: pytest.fail("nie pobieraj ponownie")
    )
    assert (
        lod1.ensure_zip(
            "https://example/1261.zip", path, expected_sha256=meta["sha256"]
        )
        == meta
    )
    with pytest.raises(ValueError, match="SHA-256"):
        lod1.ensure_zip("https://example/1261.zip", path, expected_sha256="0" * 64)
