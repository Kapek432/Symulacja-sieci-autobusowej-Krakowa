"""Pomiar doby city-wide i kosztu joba kalibracji na bieżącej maszynie (#22)."""

import argparse
import hashlib
import json
import logging
import os
import platform
import resource
import statistics
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from datetime import date
from importlib.metadata import version
from pathlib import Path

import yaml

from krakbus.calib.registry import ModelRegistry
from krakbus.config import DEFAULT_CONFIG, ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.sim.network import Network, build_network
from krakbus.sim.run import _end_delays, simulate
from krakbus.validation.queue import available_memory_gib, run_ordered

logger = logging.getLogger(__name__)

# Artefakty fitu linii, które muszą być identyczne niezależnie od liczby jobów.
COMPARED = ("route.yaml", "best.yaml", "trials.parquet")


def hardware_info() -> dict:
    """Opisuje maszynę i środowisko pomiaru.

    Returns:
        Model CPU, liczba procesorów, pamięć całkowita w GiB, system, wersje
        bibliotek numerycznych i commit git.
    """
    cpu = platform.processor()
    meminfo = Path("/proc/meminfo")
    total = None
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemTotal:"):
                total = int(line.split()[1]) / 1024**2
    except OSError:
        pass
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        check=False,
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return {
        "cpu": cpu,
        "cpus": os.cpu_count(),
        "memory_total_gib": round(total, 1) if total else None,
        "os": platform.platform(),
        "versions": {
            "python": platform.python_version(),
            **{name: version(name) for name in ("numpy", "pandas", "simpy", "optuna")},
        },
        "git_commit": commit,
    }


def city_network(day: str) -> Network:
    """Buduje sieć całej doby z lokalnych feedów GTFS.

    Args:
        day: Data obsługi YYYY-MM-DD.

    Returns:
        Sieć dnia wszystkich linii.
    """
    cfg = load_config()
    schedule = load_schedule(cfg.data.raw_dir / "static")
    return build_network(index_schedule(schedule), day, cfg.data.timezone)


def city_once(
    day: str,
    engine: str,
    seed: int,
    registry: Path,
    *,
    network_loader: Callable[[str], Network] = city_network,
    processed: Path | None = None,
) -> dict:
    """Mierzy jedną dobę city-wide w bieżącym procesie.

    Model pochodzi z rejestru: linie z modelem lokalnym i fallback grupowy dla
    pozostałych, jak w ocenie city.

    Args:
        day: Data obsługi YYYY-MM-DD.
        engine: Silnik `simpy` albo `fast` (tylko gamma=0).
        seed: Ziarno szumu.
        registry: Katalog rejestru modeli.
        network_loader: Funkcja budująca sieć dnia.
        processed: Katalog przetworzonych danych z `chains/` dla warunku
            brzegowego `observed`; None bierze katalog z configu projektu.

    Returns:
        Czasy w sekundach (`network_s`, `engine_s`, `elapsed_s`, `total_s`),
        liczebności i szczytowa pamięć procesu `max_rss_mib`.
    """
    started = time.perf_counter()
    net = network_loader(day)
    network_s = time.perf_counter() - started
    routes = sorted(net.trips.route_id.astype(str).unique())
    sim_cfg, _ = ModelRegistry.load(registry).resolve(routes)
    processed = processed or load_config().data.processed_dir
    end = _end_delays(processed, day) if sim_cfg.boundary == "observed" else None
    events, meta = simulate(net, sim_cfg, None, "city", seed, engine, end)
    return {
        "date": day,
        "engine": engine,
        "seed": seed,
        "n_routes": len(routes),
        "n_trips": meta["n_trips"],
        "n_events": len(events),
        "network_s": round(network_s, 3),
        "engine_s": meta["engine_s"],
        "elapsed_s": meta["elapsed_s"],
        "total_s": round(time.perf_counter() - started, 3),
        # Linux podaje ru_maxrss w KiB.
        "max_rss_mib": round(
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1
        ),
    }


def summarize_runs(runs: list[dict]) -> dict:
    """Streszcza liczbowe pola przebiegów medianą i zakresem.

    Args:
        runs: Wyniki `city_once` jednego silnika.

    Returns:
        Dla każdego pola liczbowego słownik `median`, `min` i `max`.
    """
    fields = [k for k, v in runs[0].items() if isinstance(v, int | float)]
    return {
        k: {
            "median": statistics.median(r[k] for r in runs),
            "min": min(r[k] for r in runs),
            "max": max(r[k] for r in runs),
        }
        for k in fields
    }


def profile_city(
    day: str, engines: list[str], seeds: list[int], registry: Path
) -> dict:
    """Mierzy dobę city-wide dla silników i seedów w osobnych procesach.

    Osobny proces na przebieg daje szczytową pamięć bez wpływu poprzednich.

    Args:
        day: Data obsługi YYYY-MM-DD.
        engines: Silniki do porównania.
        seeds: Ziarna szumu.
        registry: Katalog rejestru modeli.

    Returns:
        Przebiegi i ich podsumowanie według silnika.
    """
    result = {}
    for engine in engines:
        runs = []
        for seed in seeds:
            logger.info("city %s %s seed %d", day, engine, seed)
            out = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "krakbus.validation.profile",
                    "city-once",
                    "--date",
                    day,
                    "--engine",
                    engine,
                    "--seed",
                    str(seed),
                    "--registry",
                    str(registry),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            runs.append(json.loads(out.stdout.strip().splitlines()[-1]))
        result[engine] = {"runs": runs, "summary": summarize_runs(runs)}
    return result


def _digest(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def compare_runs(first: Path, second: Path, routes: list[str]) -> dict:
    """Porównuje bajtowo artefakty fitu tych samych linii z dwóch przebiegów.

    Args:
        first: Katalog przebiegu z podkatalogami `<linia>/route-<linia>/`.
        second: Drugi katalog o tym samym układzie.
        routes: Porównywane linie.

    Returns:
        `identical`, lista różnic `<linia>/<plik>` oraz liczba porównanych plików.
    """
    differences, compared = [], 0
    for route in routes:
        for name in COMPARED:
            a = _digest(first / route / f"route-{route}" / name)
            b = _digest(second / route / f"route-{route}" / name)
            if a is None and b is None:
                continue
            compared += 1
            if a != b:
                differences.append(f"{route}/{name}")
    return {
        "identical": not differences,
        "differences": differences,
        "compared": compared,
    }


class _MemorySampler(threading.Thread):
    """Śledzi największy spadek `MemAvailable` względem stanu początkowego."""

    def __init__(self):
        super().__init__(daemon=True)
        self.baseline = available_memory_gib() or 0.0
        self.peak = 0.0
        self.done = threading.Event()

    def run(self):
        while not self.done.wait(0.5):
            current = available_memory_gib()
            if current is not None:
                self.peak = max(self.peak, self.baseline - current)


def profile_queue(
    snapshot: Path,
    registry: Path,
    routes: list[str],
    trials: int,
    route_jobs: int,
    work: Path,
) -> dict:
    """Sprawdza determinizm kolejki i mierzy koszt joba kalibracji linii.

    Te same linie są dopasowywane dwa razy przez harmonogram kolejki: z jednym
    jobem i z `route_jobs` jobami. Wyniki nie trafiają do żadnego rejestru.

    Args:
        snapshot: Migawka treningowa (może być lokalna, testowa).
        registry: Rejestr warstw globalnej i grupowej.
        routes: Linie spoza walidacji, po jednej na job.
        trials: Łączny budżet prób na linię, z baseline'em.
        route_jobs: Liczba jobów w drugim przebiegu, > 1.
        work: Pusty katalog roboczy.

    Returns:
        Czasy obu przebiegów, czas na próbę, szczytowa pamięć joba w GiB
        (z jednego joba) i wynik porównania artefaktów.

    Raises:
        ValueError: Katalog roboczy istnieje albo job zakończył się błędem.
    """
    if work.exists():
        raise ValueError("katalog roboczy istnieje; podaj nowy")
    work.mkdir(parents=True)
    raw = yaml.safe_load(DEFAULT_CONFIG.read_text())
    raw["calibration"]["batch"]["default_trials"] = trials
    config = work / "config.yaml"
    config.write_text(yaml.safe_dump(raw, sort_keys=False))
    runs = {}
    for jobs in (1, route_jobs):
        folder = work / f"jobs-{jobs}"
        folder.mkdir()

        def launch(route, folder=folder):
            log = (folder / f"{route}.log").open("a")
            with log:
                return subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "krakbus.calib.batch",
                        "--snapshot",
                        str(snapshot),
                        "--registry",
                        str(registry),
                        "--routes",
                        route,
                        "--output",
                        str(folder / route),
                        "--config",
                        str(config),
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )

        sampler = _MemorySampler()
        sampler.start()
        started = time.perf_counter()
        results = run_ordered(routes, jobs, launch, lambda route: True)
        elapsed = time.perf_counter() - started
        sampler.done.set()
        sampler.join()
        failed = [r.job for r in results if r.returncode != 0]
        if failed:
            raise ValueError(f"joby zakończone błędem: {failed}; logi w {folder}")
        runs[jobs] = {
            "elapsed_s": round(elapsed, 1),
            "peak_memory_gib": round(sampler.peak, 2),
        }
        logger.info("route_jobs=%d: %.1f s", jobs, elapsed)
    return {
        "runs": {str(k): v for k, v in runs.items()},
        "seconds_per_trial": round(runs[1]["elapsed_s"] / (len(routes) * trials), 2),
        "speedup": round(runs[1]["elapsed_s"] / runs[route_jobs]["elapsed_s"], 2),
        "memory_per_job_gib_measured": runs[1]["peak_memory_gib"],
        "comparison": compare_runs(
            work / "jobs-1", work / f"jobs-{route_jobs}", routes
        ),
    }


def main(argv: list[str] | None = None) -> None:
    """Uruchamia polecenia `city`, `city-once` i `queue`.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    city = commands.add_parser("city", help="doba city-wide dla silników i seedów")
    city.add_argument("--date", required=True)
    city.add_argument("--engines", nargs="+", default=["fast", "simpy"])
    city.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    city.add_argument("--registry", type=Path, default=ROOT / "configs/calib")
    city.add_argument("--out", type=Path, required=True)
    once = commands.add_parser("city-once", help="jeden przebieg (proces potomny)")
    once.add_argument("--date", required=True)
    once.add_argument("--engine", required=True)
    once.add_argument("--seed", type=int, required=True)
    once.add_argument("--registry", type=Path, required=True)
    queue = commands.add_parser("queue", help="determinizm i koszt joba kalibracji")
    queue.add_argument("--snapshot", type=Path, required=True)
    queue.add_argument("--registry", type=Path, default=ROOT / "configs/calib")
    queue.add_argument("--routes", nargs="+", required=True)
    queue.add_argument("--trials", type=int, default=6)
    queue.add_argument("--route-jobs", type=int, default=3)
    queue.add_argument("--work", type=Path, required=True)
    queue.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    setup_logging()
    if args.command == "city-once":
        result = city_once(args.date, args.engine, args.seed, args.registry)
        sys.stdout.write(json.dumps(result) + "\n")
        return
    if args.command == "city":
        result = profile_city(args.date, args.engines, args.seeds, args.registry)
        settings = {"date": args.date, "engines": args.engines, "seeds": args.seeds}
    else:
        result = profile_queue(
            args.snapshot.resolve(),
            args.registry.resolve(),
            args.routes,
            args.trials,
            args.route_jobs,
            args.work.resolve(),
        )
        settings = {
            "snapshot": str(args.snapshot),
            "snapshot_note": "lokalna migawka testowa, poza rejestrem",
            "routes": args.routes,
            "trials": args.trials,
            "route_jobs": args.route_jobs,
        }
    payload = {
        "benchmark": f"profile-{args.command}",
        "generated": date.today().isoformat(),
        "hardware": hardware_info(),
        "settings": settings,
        "result": result,
    }
    args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    logger.info("zapisano %s", args.out)


if __name__ == "__main__":
    main()
