"""prepare-calibration: preview, wersje splitu i samowystarczalne migawki M3."""

import argparse
import logging
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.split import eligible, identifier, propose, save_split
from krakbus.calib.summary import Settings, prepare_support, summarize
from krakbus.config import DEFAULT_CONFIG, ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.observed.days import load_special_days
from krakbus.observed.events import index_schedule
from krakbus.observed.manifest import load_manifest, manifest_hash
from krakbus.observed.split import day_generations
from krakbus.observed.store import day_path, load_days
from krakbus.sim.network import build_network
from krakbus.sim.params import DEFAULT_SIM_CONFIG, load_sim_config

logger = logging.getLogger("prepare_calibration")


def inspect_inputs(processed: Path, days: list[str]) -> tuple[dict, pd.Series]:
    """Weryfikuje manifest i zdarzenia wszystkich zadanych dni.

    Ścisły odczyt: żadnego cichego pomijania pliku lub dnia bez manifestu.

    Args:
        processed: Katalog przetworzonych danych wejściowych.
        days: Daty dni; bootstrap dopuszcza powtórzenia.

    Returns:
        Skróty wejść i seria przypisująca dniom generacje GTFS.
    """
    manifest = load_manifest(processed / "manifest.json")["days"]
    fingerprints = {}
    generations = []
    for day in days:
        if day not in manifest:
            raise ValueError(f"brak dnia w manifeście: {day}")
        fingerprint = {"pipeline": manifest[day]["fingerprint"]}
        for kind in ["events", "chains"]:
            path = day_path(processed, day, kind)
            fingerprint[kind] = sha256(path)
        ev = pd.read_parquet(
            day_path(processed, day), columns=["service_date", "service_id"]
        )
        if ev.empty or set(ev.service_date.astype(str)) != {day}:
            raise ValueError(f"pusty lub obcy dzień w events: {day}")
        generations.append(day_generations(ev))
        fingerprints[day] = fingerprint
    return fingerprints, pd.concat(generations) if generations else pd.Series(dtype=str)


def settings_from(config_path: Path, sim_path: Path) -> Settings:
    """Łączy ustawienia statystyk z konfiguracją symulacji.

    Args:
        config_path: Ścieżka pliku konfiguracji eksperymentu.
        sim_path: Ścieżka konfiguracji symulacji.

    Returns:
        Progi, kwantyle, okresy i okna używane do budowy statystyk.
    """
    raw = yaml.safe_load(config_path.read_text())["calibration"]
    sim = load_sim_config(sim_path)
    return Settings(
        periods=sim.model.periods,
        quantiles=tuple(raw["quantiles"]),
        reserve_bins_s=tuple(raw["reserve_bins_s"]),
        ontime_tolerance_s=float(raw["ontime_tolerance_s"]),
        min_n=int(raw["min_n"]),
        u_window_s=sim.model.u.window_s,
        u_min_pairs=int(raw["u_min_pairs"]),
    )


def build_snapshot(
    cfg, config_path, sim_path, split, fingerprints, experiment_id, routes
):
    """Utrwala wejścia statystyk i symulacji dla wybranej wersji podziału.

    Wszystkie wejścia objective i DES utrwalone; valid tylko kontrola/kopia wejść.

    Args:
        cfg: Konfiguracja ścieżek projektu.
        config_path: Ścieżka pliku konfiguracji eksperymentu.
        sim_path: Ścieżka konfiguracji symulacji.
        split: Wersjonowany podział dat na calib i valid.
        fingerprints: Skróty wejść przypisane do dat i plików.
        experiment_id: Identyfikator niezmiennej wersji eksperymentu.
        routes: Identyfikatory wybranych linii.

    Returns:
        Ścieżka przygotowanej migawki eksperymentu.
    """
    settings = settings_from(config_path, sim_path)
    processed = cfg.data.processed_dir
    idx = index_schedule(load_schedule(cfg.data.raw_dir / "static"))
    tables, sources, plans, observations, chain_frames, networks = (
        {},
        {"config.yaml": config_path, "sim.yaml": sim_path},
        [],
        [],
        [],
        {},
    )
    for day in split["calib"] + split["valid"]:
        for kind in ["events", "chains"]:
            sources[f"raw/{kind}/{day}.parquet"] = day_path(processed, day, kind)
        if day not in split["calib"]:
            continue
        ev = pd.read_parquet(day_path(processed, day))
        chains = pd.read_parquet(day_path(processed, day, "chains"))
        if not chains.empty and set(chains.service_date.astype(str)) != {day}:
            raise ValueError(f"obcy dzień w chains: {day}")
        net = build_network(idx, day, cfg.data.timezone)
        networks[day] = {"day_start": net.day_start}
        tables[f"network/{day}/trips.parquet"] = net.trips.reset_index()
        tables[f"network/{day}/stop_times.parquet"] = net.stop_times
        tables[f"network/{day}/segments.parquet"] = net.segments.reset_index()
        plan = net.stop_times.merge(
            net.trips[["route_id", "prev_trip"]], left_on="trip_id", right_index=True
        )
        plan["service_date"] = day
        plans.append(plan)
        observations.append(ev)
        chain_frames.append(chains)
    ev = pd.concat(observations, ignore_index=True)
    plan = pd.concat(plans, ignore_index=True)
    chains = pd.concat(chain_frames, ignore_index=True)
    support = prepare_support(ev, plan, chains, settings, routes)
    summary = summarize(ev, support, source="obs")
    if support.segments.empty:
        raise ValueError(f"brak odcinków calib dla linii {routes}")
    # Boundary z dobrych, niejednoznacznie przypisanych końców, zgodnie z normalizacją S.
    last = (
        plan.sort_values(["service_date", "trip_id", "stop_sequence"])
        .groupby(["service_date", "trip_id"])
        .tail(1)
    )
    boundary = last[["service_date", "trip_id", "stop_sequence"]].merge(
        support.observed, on=["service_date", "trip_id", "stop_sequence"]
    )
    tables |= {
        "observed.parquet": support.observed,
        "plan.parquet": plan,
        "support/segments.parquet": support.segments,
        "support/loops.parquet": support.loops,
        "boundary.parquet": boundary.dropna(subset=["arr_delay_s"]),
        "summary.parquet": summary.reset_index(),
    }
    # Konfiguracja/kod są częścią tożsamości przygotowania, a nie bieżącym stanem na wznowieniu.
    code = {
        str(p.relative_to(ROOT)): sha256(p)
        for p in sorted((ROOT / "src").rglob("*.py"))
    }
    metadata = {
        "split": split,
        "fingerprints": fingerprints,
        "settings": asdict(settings),
        "config": yaml.safe_load(config_path.read_text()),
        "sim_config": yaml.safe_load(sim_path.read_text()),
        "networks": networks,
        "routes": routes,
        "coverage": support.coverage,
        "code": code,
    }
    expected = {
        f"raw/{kind}/{day}.parquet": fingerprints[day][kind]
        for day in split["calib"] + split["valid"]
        for kind in ["events", "chains"]
    }
    out = create_snapshot(
        processed / "calib",
        experiment_id,
        metadata,
        tables,
        sources,
        expected_sources=expected,
    )
    logger.info(
        "migawka %s; pokrycie %s\n%s", out, support.coverage, summary.to_string()
    )
    return out


def main(argv: list[str] | None = None) -> None:
    """Uruchamia interfejs CLI: prepare-calibration: preview, wersje splitu i samowystarczalne migawki M3.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.

    Raises:
        ValueError: Najpierw --freeze; split już zamrożony; użyj --refresh lub
            --extend-calib; najpierw jawnie --freeze / --refresh; snapshot wymaga
            aktywnej wersji.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--sim-config", type=Path, default=DEFAULT_SIM_CONFIG)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--freeze", action="store_true")
    action.add_argument("--refresh", action="store_true")
    action.add_argument("--extend-calib", nargs="+", metavar="DATE")
    action.add_argument("--activate-split", metavar="ID")
    action.add_argument("--verify-snapshot", metavar="ID")
    parser.add_argument("--dry-run", action="store_true", help="preview bez zapisów")
    parser.add_argument("--snapshot", metavar="EXPERIMENT_ID")
    parser.add_argument(
        "--routes", nargs="+", default=["179", "169", "174", "173", "144", "124"]
    )
    args = parser.parse_args(argv)
    setup_logging()
    cfg = load_config(args.config)
    config_dir = cfg.days.split_file.parent
    if args.verify_snapshot:
        path = cfg.data.processed_dir / "calib" / identifier(args.verify_snapshot)
        meta = verify_snapshot(path)
        logger.info(
            "SHA poprawne: %s; split %s", path, meta["metadata"]["split"]["split_id"]
        )
        return
    active = cfg.days.split_file
    parent = yaml.safe_load(active.read_text()) if active.exists() else None
    if args.activate_split:
        path = config_dir / "calib/splits" / (identifier(args.activate_split) + ".yaml")
        selected = yaml.safe_load(path.read_text())
        logger.info(
            "aktywacja %s: calib=%s valid=%s",
            selected["split_id"],
            selected["calib"],
            selected["valid"],
        )
        if not args.dry_run:
            save_split(selected, config_dir, activate=True)
        return
    registry = load_days(cfg.data.processed_dir)
    special = set(load_special_days(cfg.days.special_days_file))
    days = eligible(registry, special)
    fingerprints, generations = inspect_inputs(cfg.data.processed_dir, days)
    if (args.refresh or args.extend_calib) and parent is None:
        raise ValueError("najpierw --freeze")
    proposal = propose(
        registry,
        generations,
        special,
        parent=parent,
        extend=args.extend_calib,
        valid_fraction=cfg.days.valid_fraction,
        manifest=manifest_hash(cfg.data.processed_dir / "manifest.json"),
        fingerprints=fingerprints,
    )
    logger.info(
        "split %s, rodzic %s\ncalib=%s\nvalid=%s",
        proposal["split_id"],
        proposal["parent_id"],
        proposal["calib"],
        proposal["valid"],
    )
    for generation in sorted(set(generations)):
        group = set(generations[generations == generation].index)
        logger.info(
            "GTFS %s: calib=%d valid=%d",
            generation,
            len(group & set(proposal["calib"])),
            len(group & set(proposal["valid"])),
        )
        if not group & set(proposal["valid"]):
            logger.warning("GTFS %s bez osobnego valid", generation)
    omitted = registry.loc[
        ~registry.service_date.isin(days), ["service_date", "status"]
    ]
    logger.info(
        "poza próbą (status/weekend/special):\n%s", omitted.to_string(index=False)
    )
    logger.info(
        "nowe valid=%s; nowe calib=%s",
        sorted(set(proposal["valid"]) - set(parent["valid"] if parent else [])),
        sorted(set(proposal["calib"]) - set(parent["calib"] if parent else [])),
    )
    if args.dry_run:
        return
    if args.freeze or args.refresh or args.extend_calib:
        if args.freeze and parent and proposal != parent:
            raise ValueError("split już zamrożony; użyj --refresh lub --extend-calib")
        save_split(proposal, config_dir, activate=True)
    if args.snapshot:
        if not active.exists() or yaml.safe_load(active.read_text()) != proposal:
            raise ValueError(
                "najpierw jawnie --freeze / --refresh; snapshot wymaga aktywnej wersji"
            )
        build_snapshot(
            cfg,
            args.config,
            args.sim_config,
            proposal,
            fingerprints,
            args.snapshot,
            args.routes,
        )


if __name__ == "__main__":
    main()
