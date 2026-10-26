"""Versioned city bundle contract and configuration validation."""

import math
import re
from pathlib import Path, PurePosixPath

import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON


def safe_path(value: str) -> str:
    """Sprawdza względną ścieżkę wewnątrz paczki.

    Args:
        value: Ścieżka POSIX bez pustych segmentów, .., dwukropka i backslashy.

    Returns:
        Oryginalna ścieżka po walidacji.

    Raises:
        ValueError: Ścieżka jest pusta, absolutna albo zawiera niedozwolony segment.
    """
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or ":" in value
        or PurePosixPath(value).is_absolute()
        or any(p in ("..", ".", "") for p in value.split("/"))
    ):
        raise ValueError(f"Niebezpieczna sciezka paczki: {value}")
    return value


def load_city_settings(config: Path = DEFAULT_CONFIG) -> dict:
    """Wczytuje i scala konfigurację miasta z ustawieniami źródeł.

    Args:
        config: Ścieżka YAML projektu.

    Returns:
        Słownik unity_city rozszerzony o geoportal i osm_settings.

    Raises:
        ValueError: Rozmiar kafelka albo poziomy szczegółowości są niepoprawne.
    """
    raw = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    s = dict(raw["unity_city"])
    s["geoportal"] = raw["geoportal"]
    s["osm_settings"] = raw["unity_osm"]
    if not math.isfinite(s["tile_size_m"]) or s["tile_size_m"] <= 0:
        raise ValueError("Niepoprawny tile_size_m")
    validate_levels(s["levels"])
    return s


def validate_levels(levels: list) -> None:
    """Sprawdza rozmiary i zagnieżdżenie poziomów szczegółowości.

    Liczba komórek n-1 musi być potęgą dwójki i zmniejszać się dwukrotnie. Dzięki temu
    grubsze węzły są podzbiorem drobniejszych.

    Args:
        levels: Lista grid_size i texture_size od najdokładniejszego poziomu.

    Raises:
        ValueError: Lista jest pusta, rozmiar niepoprawny lub poziomy nie są
            zagnieżdżone.
    """
    if not levels:
        raise ValueError("Brak poziomow")
    previous = None
    for level in levels:
        # n węzłów tworzy n-1 komórek; potęga dwójki umożliwia wspólny podzbiór LOD.
        n, t = level["grid_size"], level["texture_size"]
        if (
            not isinstance(n, int)
            or n < 3
            or n > 2049
            or (n - 1) & (n - 2)
            or not isinstance(t, int)
            or t < 16
            or t > 4096
        ):
            raise ValueError("Niepoprawne poziomy siatki/tekstury")
        if previous and (n - 1 != (previous[0] - 1) // 2 or t != previous[1] // 2):
            raise ValueError("Poziomy musza byc zagniezdzone")
        previous = (n, t)


def validate_city_manifest(value: dict) -> dict:
    """Sprawdza kontrakt geometrii, datum i metadanych manifestu.

    Sprawdzenie formatu hashy i ścieżek nie zastępuje odczytu plików; ich treść
    weryfikuje check_coverage.

    Args:
        value: Wczytany słownik city.json.

    Returns:
        Ten sam słownik po kontroli struktury.

    Raises:
        ValueError: Format, origin, granice, poziomy, ścieżki lub metadane plików są
            niepoprawne.
    """
    try:
        if value["schema_version"] != 1 or value["vertical_datum"] != "PL-EVRF2007-NH":
            raise ValueError("Niepoprawny format lub datum miasta")
        origin = value["origin"]
        if not (
            abs(origin["lat"] - ORIGIN_LAT) <= 1e-7
            and abs(origin["lon"] - ORIGIN_LON) <= 1e-7
        ):
            raise ValueError("Niezgodny origin miasta")
        size = value["tile_size_m"]
        if (
            not math.isfinite(size)
            or size <= 0
            or not math.isfinite(value["height_origin_m"])
        ):
            raise ValueError("Niepoprawny rozmiar lub wysokosc")
        validate_levels(value["levels"])
        bounds = value["local_rect"]
        if (
            len(bounds) != 4
            or not all(map(math.isfinite, bounds))
            or bounds[0] >= bounds[2]
            or bounds[1] >= bounds[3]
        ):
            raise ValueError("Niepoprawne granice miasta")
        ids = set()
        if not value["tiles"]:
            raise ValueError("Brak kafelkow")
        for tile in value["tiles"]:
            ix, iz = tile["ix"], tile["iz"]
            if (
                type(ix) is not int
                or type(iz) is not int
                or tile["id"] != f"{ix}_{iz}"
                or tile["id"] in ids
            ):
                raise ValueError("Niepoprawny lub powtorzony identyfikator kafelka")
            ids.add(tile["id"])
            rect = [ix * size, iz * size, (ix + 1) * size, (iz + 1) * size]
            if (
                tile["rect"] != rect
                or rect[0] < bounds[0]
                or rect[1] < bounds[1]
                or rect[2] > bounds[2]
                or rect[3] > bounds[3]
            ):
                raise ValueError("Niezgodne granice kafelka")
            if len(tile["levels"]) != len(value["levels"]):
                raise ValueError("Brak poziomow kafelka")
            for level in tile["levels"]:
                for key in ("heights", "mask", "texture", "osm"):
                    name = safe_path(level[key])
                    info = level["files"][name]
                    if (
                        not re.fullmatch(r"[0-9a-f]{64}", info["sha256"])
                        or type(info["bytes"]) is not int
                        or info["bytes"] < 0
                    ):
                        raise ValueError("Niepoprawny SHA-256 lub rozmiar pliku")
                if "map_texture" in level:
                    name = safe_path(level["map_texture"])
                    if (
                        name not in level["files"]
                        or type(level.get("map_texture_size")) is not int
                        or not 16 <= level["map_texture_size"] <= 4096
                    ):
                        raise ValueError("Niepoprawna tekstura mapy")
                for name in level["files"]:
                    safe_path(name)
        return value
    except (KeyError, TypeError, OverflowError) as exc:
        raise ValueError(f"Niekompletny city.json: {exc}") from exc
