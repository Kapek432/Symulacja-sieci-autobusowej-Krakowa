"""Weryfikuje, odtwarza publikacje i pakuje końcową serię bez ponownego dopasowania."""

import argparse
import hashlib
import io
import json
import logging
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "docs/benchmarks/final-v1/reproduction-manifest.json"
BASE_LOCATION = "data/processed/final-v1"
EXTENDED_LOCATION = "data/processed/final-v1-extended-test"
PANEL_LOCATION = "apps/panel-walidacji"
LOCAL_DOCUMENTS = (
    Path("docs/DZIENNIK.md"),
    Path("docs/meetings"),
    Path("docs/materialy/PUNKTY_DO_SPOTKANIA.md"),
    Path("docs/milestones"),
    Path("docs/superpowers"),
    Path("docs/results/PONOWIONE_EKSPERYMENTY_DES.md"),
)
RESULTS = Path("docs/results")
BASE_PUBLISHERS = [
    "publish_final_mc.py",
    "final_fit_diagnostics.py",
    "publish_final_replay_audit.py",
]
PUBLISHERS = [
    "publish_final_test.py",
    "publish_final_spatial.py",
    "publish_final_distributions.py",
    "publish_final_shared.py",
    "publish_final_propagation.py",
    "publish_final_detailed.py",
    "publish_final_disruptions.py",
    "publish_final_buffer_301.py",
    "publish_final_reserve_bus.py",
    "publish_final_arena.py",
    "publish_final_mc.py",
    "publish_final_chronology_audit.py",
    "final_fit_diagnostics.py",
    "publish_final_rankings.py",
    "publish_final_replay_audit.py",
]
logger = logging.getLogger(__name__)


def digest(path):
    """Oblicza SHA-256 strumieniowo, bez wczytania całego artefaktu do RAM."""
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda stream=stream: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_files(root, files):
    """Odrzuca brak, inną zawartość i ścieżki wychodzące poza weryfikowany katalog."""
    root = Path(root).resolve()
    for name, checksum in files.items():
        path = root / name
        if (
            not path.resolve().is_relative_to(root)
            or not path.is_file()
            or digest(path) != checksum
        ):
            raise ValueError("Niezgodny lub brakujący plik: " + name)


def panel_files(root):
    """Wybiera pliki potrzebne do uruchomienia panelu bez lokalnych buildów."""
    panel = root / PANEL_LOCATION
    if panel.is_symlink() or panel.parent.is_symlink():
        return
    for pattern in (
        ".gitignore",
        "README.md",
        "index.html",
        "metrics.test.mjs",
        "map.test.mjs",
        "experiments.test.mjs",
        "package.json",
        "package-lock.json",
        "tsconfig.json",
        "src/*.ts",
        "src/*.tsx",
        "src/*.css",
        "src/agh-logo.jpg",
    ):
        for path in sorted(panel.glob(pattern)):
            if (
                path.is_file()
                and not path.is_symlink()
                and not path.parent.is_symlink()
            ):
                yield str(path.relative_to(root)), path


def local_document(relative):
    """Rozpoznaje materiały robocze i kopie raportów generowane w repozytorium."""
    return any(relative.is_relative_to(item) for item in LOCAL_DOCUMENTS) or (
        relative.parent == RESULTS and relative.match("FINAL_*.md")
    )


def public_files(root):
    """Wybiera źródła, testy, konfiguracje i dokumentację potrzebne w pakiecie analiz."""
    suffixes = {
        ".py",
        ".cs",
        ".csx",
        ".md",
        ".tex",
        ".sty",
        ".bib",
        ".yaml",
        ".yml",
        ".json",
        ".csv",
        ".png",
        ".jpg",
        ".pdf",
        ".toml",
        ".lock",
    }
    for folder in ["src", "tools", "tests", "configs", "docs"]:
        for path in sorted((root / folder).rglob("*")):
            relative = path.relative_to(root)
            rel = str(relative)
            if (
                path.is_file()
                and not path.is_symlink()
                and path.suffix in suffixes
                and "__pycache__" not in path.parts
                and rel != MANIFEST
                and rel != "docs/raport/main.pdf"
                and not rel.startswith("docs/raport/generated/")
                and not local_document(relative)
            ):
                yield rel, path
    yield from panel_files(root)
    for name in [
        "README.md",
        "pyproject.toml",
        "uv.lock",
        ".python-version",
    ]:
        path = root / name
        if path.is_file():
            yield name, path


def data_files(data):
    """Wylicza fizyczne pliki analiz; pomija replaye Unity i dowiązania workerów."""
    for path in sorted(data.rglob("*")):
        rel = path.relative_to(data)
        if (
            path.is_file()
            and not path.is_symlink()
            and not rel.parts[0].startswith("unity-")
            and rel.parts[0] != "queue-logs"
        ):
            yield str(rel), path


def lock(root, data, extended=None):
    """Zapisuje identyfikację pakietu bez modyfikowania artefaktów badań."""
    public = {name: digest(path) for name, path in public_files(root)}
    private = {name: digest(path) for name, path in data_files(data)}
    record = {
        "schema_version": 1,
        "purpose": "Verify/report, no fitting or new simulations",
        "files": public,
        "data_files": private,
        "data_bytes": sum((data / name).stat().st_size for name in private),
        "data_location": BASE_LOCATION,
        "publishers": PUBLISHERS
        if extended is None
        else [*BASE_PUBLISHERS, "publish_extended_test.py"],
        "excluded": [
            "Unity replay bundles and map assets",
            "Directory symlinks used by training workers",
        ],
        "python": sys.version.split()[0],
    }
    if extended is not None:
        record["extended_data_location"] = EXTENDED_LOCATION
        record["extended_data_files"] = {
            name: digest(path) for name, path in data_files(extended)
        }
        record["data_bytes"] += sum(
            (extended / name).stat().st_size for name in record["extended_data_files"]
        )
    (root / MANIFEST).write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    )
    return record


def report_stage(repo, data, output, publishers=None, *, extended=None):
    """Odtwarza publikacje w fizycznej kopii kodu i dokumentacji, zachowując checkout."""
    repo, data, output = (
        Path(repo).resolve(),
        Path(data).resolve(),
        Path(output).resolve(),
    )
    sources = [repo / folder for folder in ["src", "tools", "configs", "docs"]] + [data]
    if extended is not None:
        extended = Path(extended).resolve()
        sources.append(extended)
    # Staging powstaje obok wyniku, więc nie może wejść do kopiowanych źródeł.
    if any(output.is_relative_to(source) for source in sources):
        raise ValueError("Katalog wyjściowy nie może znajdować się wewnątrz źródeł")
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    ignore_patterns = shutil.ignore_patterns("__pycache__", "*.log", "*.aux", "*.xdv")

    def ignore_local_files(directory, names):
        relative = Path(directory).relative_to(repo)
        return ignore_patterns(directory, names) | {
            name for name in names if local_document(relative / name)
        }

    with tempfile.TemporaryDirectory(
        prefix=".final-report-", dir=output.parent
    ) as temporary:
        stage = Path(temporary) / "project"
        stage.mkdir()
        readme = repo / "README.md"
        if readme.is_file():
            shutil.copy2(readme, stage / readme.name)
        for folder in ["src", "tools", "configs", "docs"]:
            shutil.copytree(
                repo / folder,
                stage / folder,
                ignore=ignore_local_files,
            )
        for name, path in panel_files(repo):
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
        view = stage / "data/processed"
        view.mkdir(parents=True)
        frozen = stage / BASE_LOCATION
        frozen.mkdir()
        # Fizyczna kopia chroni źródła również przed błędnym zapisem publikatora.
        for name, path in data_files(data):
            target = frozen / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
        if extended is not None:
            extended_copy = stage / EXTENDED_LOCATION
            extended_copy.mkdir()
            for name, path in data_files(extended):
                target = extended_copy / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
        for folder in [
            "docs/results",
            "docs/benchmarks/final-v1",
            "docs/figures/final-v1",
        ]:
            (stage / folder).mkdir(parents=True, exist_ok=True)
        env = dict(
            os.environ,
            PYTHONPATH=str(stage / "src"),
            MPLCONFIGDIR=str(stage / ".mpl"),
            OPENBLAS_NUM_THREADS="1",
            OMP_NUM_THREADS="1",
        )
        scripts = (
            publishers
            if publishers is not None
            else (PUBLISHERS if extended is None else BASE_PUBLISHERS)
        )
        log = stage / "reproduction.log"
        with log.open("w") as stream:
            for script in scripts:
                logger.info("Publikacja %s", script)
                subprocess.run(
                    [sys.executable, "tools/reports/" + script],
                    cwd=stage,
                    env=env,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            if extended is not None:
                logger.info("Publikacja analiz rozszerzonego TEST")
                publication = stage / ".extended-publication"
                subprocess.run(
                    [
                        sys.executable,
                        "tools/reports/publish_extended_test.py",
                        "--root",
                        str(extended_copy),
                        "--out",
                        str(publication),
                    ],
                    cwd=stage,
                    env=env,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
                shutil.copytree(
                    publication / "docs", stage / "docs", dirs_exist_ok=True
                )
                shutil.rmtree(publication)
        # Wynik publikacji jest samodzielny; nie pozostawiamy ukrytego dowiązania do danych.
        shutil.rmtree(view)
        output_files = {
            str(p.relative_to(stage)): digest(p)
            for folder in [
                "docs/results",
                "docs/benchmarks/final-v1",
                "docs/figures/final-v1",
            ]
            for p in (stage / folder).glob("*")
            if p.is_file()
        }
        (stage / "report-manifest.json").write_text(
            json.dumps(
                {
                    "publishers": list(scripts)
                    + (["publish_extended_test.py"] if extended is not None else []),
                    "files": output_files,
                },
                indent=2,
            )
            + "\n"
        )
        stage.rename(output)
    return output


def make_archive(root, data, output, record, *, extended=None):
    """Tworzy lokalne archiwum źródeł i analiz; niczego nie wysyła do zewnętrznych usług."""
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    files = dict(record["files"])
    files[MANIFEST] = digest(root / MANIFEST)
    data_sources = {BASE_LOCATION: (data, record["data_files"])}
    if "extended_data_files" in record:
        if extended is None:
            raise ValueError("Brak katalogu rozszerzonego TEST")
        data_sources[EXTENDED_LOCATION] = (extended, record["extended_data_files"])
    sources = {name: root / name for name in files}
    for folder, (location, inventory) in data_sources.items():
        for name, checksum in inventory.items():
            files[f"{folder}/{name}"] = checksum
            sources[f"{folder}/{name}"] = location / name
    header = json.dumps(
        {"schema_version": 1, "files": files, "excluded": record["excluded"]},
        ensure_ascii=False,
        indent=2,
    ).encode()
    with tempfile.NamedTemporaryFile(
        prefix=".bundle-", dir=output.parent, delete=False
    ) as stream:
        temporary = Path(stream.name)
    try:
        with tarfile.open(temporary, "w:gz", compresslevel=1) as archive:
            info = tarfile.TarInfo("bundle-manifest.json")
            info.size = len(header)
            archive.addfile(info, io.BytesIO(header))
            for name, source in sources.items():
                archive.add(source, arcname=name, recursive=False)
        temporary.rename(output)
    finally:
        temporary.unlink(missing_ok=True)


def verify_archive(path):
    """Sprawdza każdą pozycję i SHA archiwum strumieniowo, bez rozpakowania."""
    expected, actual = None, {}
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            name = member.name
            if (
                name.startswith("/")
                or ".." in Path(name).parts
                or not member.isfile()
                or name in actual
            ):
                raise ValueError("Niedozwolony element archiwum: " + name)
            stream = archive.extractfile(member)
            if name == "bundle-manifest.json":
                if expected is not None:
                    raise ValueError("powtórzony manifest")
                expected = json.load(stream)["files"]
                continue
            h = hashlib.sha256()
            for chunk in iter(lambda stream=stream: stream.read(1024 * 1024), b""):
                h.update(chunk)
            actual[name] = h.hexdigest()
    if expected is None or any(actual.get(k) != v for k, v in expected.items()):
        raise ValueError("Archiwum nie odpowiada manifestowi")
    if set(actual) != set(expected):
        raise ValueError("Nieznane pliki w archiwum")
    return {"files": len(expected), "sha256": digest(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--phase", choices=["verify", "report", "bundle", "lock"], default="verify"
    )
    parser.add_argument("--data-root", type=Path, default=ROOT / BASE_LOCATION)
    parser.add_argument("--extended-data-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--public-only", action="store_true")
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.archive:
        logger.info("Archiwum poprawne: %s", verify_archive(args.archive))
        return
    if args.phase == "lock":
        if args.extended_data_root is not None and not args.extended_data_root.is_dir():
            parser.error("--extended-data-root wymaga istniejącego katalogu")
        record = lock(ROOT, args.data_root, args.extended_data_root)
    else:
        record = json.loads((ROOT / MANIFEST).read_text())
        verify_files(ROOT, record["files"])
        if not args.public_only:
            verify_files(args.data_root, record["data_files"])
    extended = None
    if "extended_data_files" in record and not args.public_only:
        extended = args.extended_data_root or ROOT / EXTENDED_LOCATION
        verify_files(extended, record["extended_data_files"])
    if args.phase == "report":
        if args.public_only or args.output is None:
            parser.error("report wymaga danych i nowego --output")
        report_stage(ROOT, args.data_root, args.output, extended=extended)
    elif args.phase == "bundle":
        if args.public_only or args.output is None:
            parser.error("bundle wymaga danych i nowego --output")
        make_archive(ROOT, args.data_root, args.output, record, extended=extended)
    logger.info(
        "Zakończono %s; zakres %s",
        args.phase,
        "publiczny" if args.public_only else "źródła i lokalne artefakty analiz",
    )


if __name__ == "__main__":
    main()
