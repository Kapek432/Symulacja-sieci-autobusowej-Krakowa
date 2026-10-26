"""Osobna ocena zamrożonego modelu na valid, bez refitu i zmiany wag."""

import argparse
import json
import logging
from dataclasses import asdict
from pathlib import Path

import numpy as np
import optuna
import pandas as pd

from krakbus.calib.context import CalibrationContext, select_support
from krakbus.calib.fit import RouteSpace, apply_parameters, exclusive_run
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.summary import Settings, prepare_support, summarize_canonical
from krakbus.config import ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.sim.params import load_sim_config

logger = logging.getLogger("validate_calibration")


def score_validation(features, observed, baseline, fitted):
    """Ocenia baseline i fit względem valid przy skalach i wagach z calib.

    Nowa referencja obs valid; wszystkie skale/wagi i klucze pozostają z calib.

    Args:
        features: Tabela cech indeksowana nazwą, ze skalami i wagami z calib.
        observed: Utrwalone obserwacje na ustalonym wsparciu.
        baseline: Statystyki bazowych symulacji na dniach valid.
        fitted: Statystyki modelu dopasowanego.

    Returns:
        Porównanie cech i raport odległości z jawną obsługą braków.

    Raises:
        ValueError: Niepoprawne zamrożone klucze; niepoprawne zamrożone skale/wagi;
            duplikaty kluczy statystyk.
    """
    if features.index.has_duplicates or features.empty:
        raise ValueError("niepoprawne zamrożone klucze")
    if (
        not np.isfinite(features[["scale", "weight"]]).all().all()
        or (features.scale <= 0).any()
    ):
        raise ValueError("niepoprawne zamrożone skale/wagi")
    comparison = features.copy().rename(columns={"value": "calib_observed"})
    missing = {}
    for name, frame in [
        ("observed", observed),
        ("baseline", baseline),
        ("fitted", fitted),
    ]:
        if frame.index.has_duplicates:
            raise ValueError("duplikaty kluczy statystyk")
        comparison[name] = frame.value.reindex(features.index)
        missing[name] = comparison.index[~np.isfinite(comparison[name])].tolist()
    comparison["valid_n"] = observed["n"].reindex(features.index)
    comparison["valid_n_days"] = observed["n_days"].reindex(features.index)
    report = {
        "complete": not any(missing.values()),
        "missing": missing,
        "active_features": len(features),
    }
    for name in ["baseline", "fitted"]:
        comparison[f"{name}_error"] = (
            comparison[name] - comparison.observed
        ).abs() / comparison.scale
        report[f"{name}_distance"] = (
            None
            if missing["observed"] or missing[name]
            else float((comparison[f"{name}_error"] * comparison.weight).sum())
        )
    return comparison, report


def runtime_identity():
    # Zależności legacy simulate(); nie rozszerzamy ich o nieimportowane warianty.
    # Przy dodaniu importu do legacy runnera trzeba uzupełnić tę listę.
    """Zbiera skróty chronionego kodu oraz wersje bibliotek oceny.

    Returns:
        Tożsamość runtime używanego do walidacji.
    """
    modules = (
        "__init__.py",
        "boundary.py",
        "engine.py",
        "fast.py",
        "model.py",
        "network.py",
        "noise.py",
        "params.py",
        "run.py",
    )
    protected = [ROOT / "src/krakbus/sim" / name for name in modules] + [
        ROOT / "src/krakbus/calib/summary.py"
    ]
    return {
        "code": {str(p.relative_to(ROOT)): sha256(p) for p in protected},
        "versions": {
            "optuna": optuna.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
    }


def check_runtime(contract):
    """Sprawdza zgodność silnika i statystyk z kontraktem dopasowania.

    Args:
        contract: Utrwalony kontrakt danych, kodu i ustawień dopasowania.

    Raises:
        ValueError: Runtime silnika/statystyk różni się od fitu; użyj zgodnego kodu i
            bibliotek.
    """
    current = runtime_identity()
    if (
        any(contract.get("code", {}).get(k) != v for k, v in current["code"].items())
        or contract.get("versions") != current["versions"]
    ):
        raise ValueError(
            "runtime silnika/statystyk różni się od fitu; użyj zgodnego kodu i bibliotek"
        )


def _selection(snapshot, fit):
    """Spina eksport best ze stanem badania przed odczytem zdarzeń valid."""
    prepared = verify_snapshot(fit / "prepared")
    contract = prepared["metadata"]["contract"]
    if contract["snapshot_sha256"] != sha256(snapshot / "snapshot.json"):
        raise ValueError("inna migawka niż w kontrakcie fitu")
    check_runtime(contract)
    base = load_sim_config(snapshot / "sim.yaml")
    best = load_sim_config(fit / "best.yaml")
    study = optuna.load_study(
        storage=f"sqlite:///{(fit / 'study.sqlite3').resolve()}", study_name="pilot"
    )
    if contract.get("parameter_space") == "route":
        expected = RouteSpace(contract["route"]).apply(base, study.best_params)
    else:
        expected = apply_parameters(base, study.best_params)
    if asdict(best) != asdict(expected):
        raise ValueError("best.yaml nie odpowiada wybranemu trialowi")
    result = json.loads((fit / "result.json").read_text())
    if (
        result["best_trial"] != study.best_trial.number
        or result["best_value"] != study.best_value
    ):
        raise ValueError(
            "nieaktualny eksport wyniku fitu; dokończ resume przed walidacją"
        )
    if any(t.state.name == "RUNNING" for t in study.trials):
        raise ValueError("fit ma niedokończone triale")
    return base, best, prepared, result


def validate_run(
    snapshot: Path, fit: Path, output: Path, *, static_dir: Path | None = None
):
    """Waliduje zamrożony model na dniach valid rozłącznych z calib.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        fit: Katalog źródłowego dopasowania.
        output: Katalog docelowy artefaktów.
        static_dir: Katalog statycznych rozkładów GTFS; None używa konfiguracji.

    Returns:
        Metadane niezmiennego raportu porównania baseline i fitu.

    Raises:
        ValueError: Wynik walidacji jest niezmienny; użyj --verify albo nowego katalogu;
            valid wymaga niepustych dni rozłącznych z calib; GTFS zmienił się podczas
            przygotowania walidacji; brak porównywalnych odcinków valid; obcy lub pusty
            dzień valid: wskazanego elementu; GTFS nie pokrywa poprawnych utrwalonych
            kluczy obserwacji; GTFS niezgodny z wskazanego elementu utrwalonych
            obserwacji; GTFS niezgodny z czasami planowymi utrwalonych obserwacji.
    """
    if output.exists():
        raise ValueError(
            "wynik walidacji jest niezmienny; użyj --verify albo nowego katalogu"
        )
    origin = verify_snapshot(snapshot)["metadata"]
    with exclusive_run(fit):
        base, best, frozen, fit_result = _selection(snapshot, fit)
        route = frozen["metadata"]["contract"]["route"]
        seeds = frozen["metadata"]["settings"]["seeds"]
        features = pd.read_parquet(fit / "prepared/objective.parquet").set_index(
            "feature"
        )
        days = origin["split"]["valid"]
        if not days or set(days) & set(origin["split"]["calib"]):
            raise ValueError("valid wymaga niepustych dni rozłącznych z calib")
        # SHA modelu i wag przypinamy przed przygotowaniem statystyk valid.
        sources = {
            "sim.yaml": snapshot / "sim.yaml",
            "best.yaml": fit / "best.yaml",
            "fit-result.json": fit / "result.json",
            "training-snapshot.json": snapshot / "snapshot.json",
            "fit-prepared.json": fit / "prepared/snapshot.json",
            "objective.parquet": fit / "prepared/objective.parquet",
        }
        expected_sources = {k: sha256(v) for k, v in sources.items()}
        if static_dir is None:
            static_dir = load_config(snapshot / "config.yaml").data.raw_dir / "static"
        feeds = sorted(static_dir.glob("GTFS_KRK_A_*.zip"))
        if not feeds:
            raise FileNotFoundError(f"brak GTFS w {static_dir}")
        feed_sha = {p.name: sha256(p) for p in feeds}
        idx = index_schedule(load_schedule(static_dir))
        settings = Settings(**origin["settings"])
        observations, chains, plans, networks, tables = [], [], [], {}, {}
        for day in days:
            ev = pd.read_parquet(snapshot / f"raw/events/{day}.parquet")
            chain = pd.read_parquet(snapshot / f"raw/chains/{day}.parquet")
            if set(ev.service_date.astype(str)) != {day} or (
                not chain.empty and set(chain.service_date.astype(str)) != {day}
            ):
                raise ValueError(f"obcy lub pusty dzień valid: {day}")
            net = build_network(idx, day, origin["config"]["data"]["timezone"])
            networks[day] = net
            plan = net.stop_times.merge(
                net.trips[["route_id", "prev_trip"]],
                left_on="trip_id",
                right_index=True,
            ).assign(service_date=day)
            # Nie oceniamy na rozkładzie podmienionym od wyliczenia zdarzeń.
            required = ev.loc[ev.arr_good.fillna(False) | ev.dep_good.fillna(False)]
            matched = required.merge(
                plan[
                    [
                        "trip_id",
                        "stop_sequence",
                        "stop_id",
                        "route_id",
                        "arr_s",
                        "dep_s",
                    ]
                ],
                on=["trip_id", "stop_sequence"],
                how="left",
                suffixes=("_obs", "_plan"),
                indicator=True,
                validate="many_to_one",
            )
            if matched["_merge"].ne("both").any():
                raise ValueError(
                    "GTFS nie pokrywa poprawnych utrwalonych kluczy obserwacji"
                )
            for name in ["stop_id", "route_id"]:
                if (
                    not matched[f"{name}_obs"]
                    .astype(str)
                    .eq(matched[f"{name}_plan"].astype(str))
                    .all()
                ):
                    raise ValueError(f"GTFS niezgodny z {name} utrwalonych obserwacji")
            for kind in ["arr", "dep"]:
                if not np.allclose(
                    matched[f"{kind}_s_obs"], matched[f"{kind}_s_plan"], equal_nan=True
                ):
                    raise ValueError(
                        "GTFS niezgodny z czasami planowymi utrwalonych obserwacji"
                    )
            tables[f"network/{day}/trips.parquet"] = net.trips.reset_index()
            tables[f"network/{day}/stop_times.parquet"] = net.stop_times
            tables[f"network/{day}/segments.parquet"] = net.segments.reset_index()
            observations.append(ev)
            chains.append(chain)
            plans.append(plan)
            for kind in ["events", "chains"]:
                name = f"raw/{kind}/{day}.parquet"
                sources[name] = snapshot / name
                expected_sources[name] = sha256(snapshot / name)
        if {p.name: sha256(p) for p in feeds} != feed_sha:
            raise ValueError("GTFS zmienił się podczas przygotowania walidacji")
        plan = pd.concat(plans, ignore_index=True)
        support = prepare_support(
            pd.concat(observations, ignore_index=True),
            plan,
            pd.concat(chains, ignore_index=True),
            settings,
            [route],
        )
        ends = (
            plan.sort_values(["service_date", "trip_id", "stop_sequence"])
            .groupby(["service_date", "trip_id"])
            .tail(1)
        )
        boundary = (
            ends[["service_date", "trip_id", "stop_sequence"]]
            .merge(support.observed, on=["service_date", "trip_id", "stop_sequence"])
            .dropna(subset=["arr_delay_s"])
        )
        selected = plan.loc[
            plan.route_id.astype(str).eq(route), ["service_date", "trip_id"]
        ]
        support = select_support(support, selected, [route])
        if support.segments.empty:
            raise ValueError("brak porównywalnych odcinków valid")
        ctx = CalibrationContext(
            support,
            networks,
            {
                d: boundary.loc[boundary.service_date.eq(d)]
                .set_index("trip_id")
                .arr_delay_s
                for d in days
            },
            base,
            [route],
        )
        observed = summarize_canonical(support.observed, support)
        # Te same seedy parują szum MC obu wariantów; valid nie zmienia wybranego modelu.
        baseline, fitted = ctx.evaluate(base, seeds), ctx.evaluate(best, seeds)
        comparison, report = score_validation(features, observed, baseline, fitted)
        report |= {
            "route": route,
            "partition": "valid",
            "days": days,
            "seeds": seeds,
            "coverage": support.coverage,
            "fit_selection": fit_result,
            "conditional_boundary": base.boundary,
        }
        tables |= {
            "observed.parquet": support.observed,
            "plan.parquet": plan,
            "support/segments.parquet": support.segments,
            "support/loops.parquet": support.loops,
            "boundary.parquet": boundary,
            "observed-summary.parquet": observed.reset_index(),
            "baseline-summary.parquet": baseline.reset_index(),
            "fitted-summary.parquet": fitted.reset_index(),
            "comparison.parquet": comparison.reset_index(),
        }
        metadata = {
            "partition": "valid",
            "split": origin["split"],
            "settings": asdict(settings),
            "routes": [route],
            "networks": {d: {"day_start": n.day_start} for d, n in networks.items()},
            "coverage": support.coverage,
            "report": report,
            "gtfs_sha256": feed_sha,
            "code": {
                str(p.relative_to(ROOT)): sha256(p)
                for p in sorted((ROOT / "src").rglob("*.py"))
            },
        }
        result = create_snapshot(
            output.parent,
            output.name,
            metadata,
            tables,
            sources,
            expected_sources=expected_sources,
        )
        logger.info("walidacja %s: %s", result, report)
        return result


def main(argv=None):
    """Uruchamia interfejs CLI: Osobna ocena zamrożonego modelu na valid, bez refitu i zmiany wag.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--fit", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--static-dir", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    if args.verify:
        meta = verify_snapshot(args.output)
        logger.info("SHA poprawne; %s", meta["metadata"]["report"])
        return
    if args.snapshot is None or args.fit is None:
        parser.error("wymagane --snapshot i --fit")
    validate_run(args.snapshot, args.fit, args.output, static_dir=args.static_dir)


if __name__ == "__main__":
    main()
