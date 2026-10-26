"""Content validation, measured coverage and atomic publication of city bundles."""

import hashlib
import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import shape

from krakbus.viz.city.model import safe_path, validate_city_manifest
from krakbus.viz.city.rasters import file_info


def work_identity(settings: dict, pbf_sha: str, tile_ids) -> str:
    """Oblicza tożsamość pracy zależną od geometrii i wyboru kafelków.

    Args:
        settings: Konfiguracja miasta; parametry wykonania i runtime są wyłączane z
            klucza geometrii.
        pbf_sha: SHA źródłowego snapshotu OSM.
        tile_ids: Wybrane identyfikatory kafelków albo None.

    Returns:
        Pełny SHA-256 kanonicznych wejść budowy.
    """
    geometry = {
        k: v
        for k, v in settings.items()
        if k
        not in ("runtime", "download_workers", "source_timeout_s", "source_attempts")
    }
    return hashlib.sha256(
        json.dumps([geometry, pbf_sha, tile_ids], sort_keys=True).encode()
    ).hexdigest()


def load_complete(
    destination: Path, identity: str, runtime: dict, dependencies: dict | None = None
) -> dict | None:
    """Sprawdza, czy opublikowana paczka nadaje się do wznowienia.

    Args:
        destination: Katalog zawierający city.json.
        identity: Oczekiwana tożsamość budowy.
        runtime: Oczekiwane ustawienia runtime.
        dependencies: Opcjonalny kontrakt kodu, źródeł i bibliotek.

    Returns:
        Zgodny manifest po kontroli plików i pokrycia albo None dla braku zgodnej
        paczki.

    Raises:
        ValueError: Pasująca paczka nie przechodzi kontroli kompletności.
    """
    index = Path(destination) / "city.json"
    if not index.is_file():
        return None
    manifest = json.loads(index.read_text())
    if (
        manifest.get("build_identity") != identity
        or manifest.get("runtime") != runtime
        or (dependencies is not None and manifest.get("exporter") != dependencies)
        or not manifest.get("complete")
    ):
        return None
    report = check_coverage(
        manifest, Path(destination) / safe_path(manifest["generation"])
    )
    if not report["complete"]:
        raise ValueError("Niekompletna opublikowana paczka miasta")
    return manifest


def check_coverage(manifest: dict, root: Path) -> dict:
    """Kontroluje pliki oraz pokrycie właściwej granicy miasta.

    Komórka jest poprawna tylko przy czterech poprawnych węzłach. Pokrycie liczymy po
    przecięciu z granicą miasta; bbox poza granicą nie zwiększa mianownika.

    Args:
        manifest: Manifest miasta, opcjonalnie z boundary_local.
        root: Katalog z plikami sprawdzanej generacji.

    Returns:
        Raport powierzchni w m², udziałów pokrycia, braków i kompletności.

    Raises:
        ValueError: Manifest, plik, jego SHA albo maska są niepoprawne.
    """
    validate_city_manifest(manifest)
    root = Path(root)
    for name, expected in manifest.get("extra_files", {}).items():
        path = root / safe_path(name)
        if not path.is_file() or file_info(path) != expected:
            raise ValueError(f"Brak/uszkodzony plik: {name}")
    boundary = (
        shape(manifest["boundary_local"])
        if "boundary_local" in manifest
        else shapely.box(*manifest["local_rect"])
    )
    polygons, missing = [], []
    valid_area = 0.0
    for tile in manifest["tiles"]:
        tile_area = boundary.intersection(shapely.box(*tile["rect"])).area
        polygons.append(shapely.box(*tile["rect"]))
        for number, level in enumerate(tile["levels"]):
            for name, expected in level["files"].items():
                p = root / safe_path(name)
                if not p.is_file() or file_info(p) != expected:
                    raise ValueError(f"Brak/uszkodzony plik: {name}")
            if number == 0:
                n = manifest["levels"][0]["grid_size"]
                mask = np.fromfile(root / level["mask"], "uint8").reshape(n, n)
                if (mask > 1).any():
                    raise ValueError("Niepoprawna maska")
                cells = mask[:-1, :-1] & mask[1:, :-1] & mask[:-1, 1:] & mask[1:, 1:]
                if cells.all():
                    valid_area += tile_area
                else:
                    x0, z0, x1, z1 = tile["rect"]
                    dx, dz = (x1 - x0) / (n - 1), (z1 - z0) / (n - 1)
                    absent = []
                    for row, col in np.argwhere(cells == 0):
                        absent.append(
                            shapely.box(
                                x0 + col * dx,
                                z0 + row * dz,
                                x0 + (col + 1) * dx,
                                z0 + (row + 1) * dz,
                            )
                        )
                    lost = boundary.intersection(shapely.union_all(absent)).area
                    valid_area += max(0, tile_area - lost)
                    if lost > 0:
                        missing.append(
                            {"id": tile["id"], "missing_city_area_m2": float(lost)}
                        )
    # Mianownik jest powierzchnią miasta, nie prostokątną sumą pełnych kafelków.
    uncovered = boundary.difference(shapely.union_all(polygons)).area
    return {
        "city_area_m2": boundary.area,
        "planned_city_coverage": 1 - uncovered / boundary.area,
        "valid_city_coverage": valid_area / boundary.area,
        "missing": missing,
        "tile_count": len(manifest["tiles"]),
        "complete": uncovered < 0.01 and not missing,
    }


def publish_city(staging: Path, destination: Path) -> dict:
    """Publikuje kompletną generację przez atomową podmianę indeksu.

    Args:
        staging: Katalog gotowej roboczej paczki.
        destination: Katalog publikacji z city.json i generations/.

    Returns:
        Manifest z polem generation.

    Raises:
        ValueError: Paczka lub jej pokrycie nie są kompletne.
    """
    staging, destination = Path(staging), Path(destination)
    manifest = json.loads((staging / "city.json").read_text())
    coverage = check_coverage(manifest, staging)
    if not manifest.get("complete", False) or not coverage["complete"]:
        raise ValueError(
            "Niekompletna paczka miasta; poprzedni indeks pozostaje bez zmian"
        )
    content = json.dumps(manifest, sort_keys=True).encode()
    generation = "generations/" + hashlib.sha256(content).hexdigest()[:20]
    dest = destination / generation
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        staging.replace(dest)
    else:
        check_coverage(manifest, dest)
    manifest["generation"] = generation
    temporary = destination / ".city.json.tmp"
    temporary.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    temporary.replace(destination / "city.json")
    return manifest
