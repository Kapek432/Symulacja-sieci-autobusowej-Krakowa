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
INDEX = "docs/benchmarks/final-v1/publication-index.json"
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


def public_files(root):
    """Wybiera źródła, testy, konfiguracje i dokumentację potrzebne w pakiecie analiz."""
    skip = {MANIFEST, INDEX}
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
            rel = str(path.relative_to(root))
            if (
                path.is_file()
                and not path.is_symlink()
                and path.suffix in suffixes
                and "__pycache__" not in path.parts
                and rel not in skip
                and rel != "docs/raport/main.pdf"
                and not rel.startswith("docs/raport/generated/")
            ):
                yield rel, path
    for name in [
        "README.md",
        "AGENTS.md",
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
        ):
            yield str(rel), path


def lock(root, data):
    """Zapisuje identyfikację pakietu bez modyfikowania artefaktów badań."""
    public = {name: digest(path) for name, path in public_files(root)}
    private = {name: digest(path) for name, path in data_files(data)}
    record = {
        "schema_version": 1,
        "purpose": "Verify/report, no fitting or new simulations",
        "files": public,
        "data_files": private,
        "data_bytes": sum((data / name).stat().st_size for name in private),
        "data_location": "data/processed/final-v1",
        "publishers": PUBLISHERS,
        "excluded": [
            "Unity replay bundles and map assets",
            "Directory symlinks used by training workers",
        ],
        "python": sys.version.split()[0],
    }
    (root / MANIFEST).write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    )
    return record


def report_stage(repo, data, output, publishers=None):
    """Odtwarza publikacje w fizycznej kopii kodu i dokumentacji, zachowując checkout."""
    repo, data, output = (
        Path(repo).resolve(),
        Path(data).resolve(),
        Path(output).resolve(),
    )
    sources = [repo / folder for folder in ["src", "tools", "configs", "docs"]] + [data]
    # Staging powstaje obok wyniku, więc nie może wejść do kopiowanych źródeł.
    if any(output.is_relative_to(source) for source in sources):
        raise ValueError("Katalog wyjściowy nie może znajdować się wewnątrz źródeł")
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=".final-report-", dir=output.parent
    ) as temporary:
        stage = Path(temporary) / "project"
        stage.mkdir()
        for folder in ["src", "tools", "configs", "docs"]:
            shutil.copytree(
                repo / folder,
                stage / folder,
                ignore=shutil.ignore_patterns("__pycache__", "*.log", "*.aux", "*.xdv"),
            )
        view = stage / "data/processed"
        view.mkdir(parents=True)
        frozen = view / "final-v1"
        frozen.mkdir()
        # Fizyczna kopia chroni źródła również przed błędnym zapisem publikatora.
        for name, path in data_files(data):
            target = frozen / name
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
        log = stage / "reproduction.log"
        with log.open("w") as stream:
            for script in PUBLISHERS if publishers is None else publishers:
                logger.info("Publikacja %s", script)
                subprocess.run(
                    [sys.executable, "tools/reports/" + script],
                    cwd=stage,
                    env=env,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
        # Wynik publikacji jest samodzielny; nie pozostawiamy ukrytego dowiązania do danych.
        shutil.rmtree(frozen)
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
                    "publishers": publishers if publishers is not None else PUBLISHERS,
                    "files": output_files,
                },
                indent=2,
            )
            + "\n"
        )
        stage.rename(output)
    return output


def make_archive(root, data, output, record):
    """Tworzy lokalne archiwum źródeł i analiz; niczego nie wysyła do zewnętrznych usług."""
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    files = dict(record["files"])
    files[MANIFEST] = digest(root / MANIFEST)
    files.update(
        {"data/processed/final-v1/" + k: v for k, v in record["data_files"].items()}
    )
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
            for name in files:
                source = (
                    data / name.removeprefix("data/processed/final-v1/")
                    if name.startswith("data/processed/final-v1/")
                    else root / name
                )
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
    parser.add_argument(
        "--data-root", type=Path, default=ROOT / "data/processed/final-v1"
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--public-only", action="store_true")
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.archive:
        logger.info("Archiwum poprawne: %s", verify_archive(args.archive))
        return
    if args.phase == "lock":
        record = lock(ROOT, args.data_root)
    else:
        record = json.loads((ROOT / MANIFEST).read_text())
        verify_files(ROOT, record["files"])
        if not args.public_only:
            verify_files(args.data_root, record["data_files"])
    if args.phase == "report":
        if args.public_only or args.output is None:
            parser.error("report wymaga danych i nowego --output")
        report_stage(ROOT, args.data_root, args.output)
    elif args.phase == "bundle":
        if args.public_only or args.output is None:
            parser.error("bundle wymaga danych i nowego --output")
        make_archive(ROOT, args.data_root, args.output, record)
    logger.info(
        "Zakończono %s; zakres %s",
        args.phase,
        "publiczny" if args.public_only else "źródła i lokalne artefakty analiz",
    )


if __name__ == "__main__":
    main()
