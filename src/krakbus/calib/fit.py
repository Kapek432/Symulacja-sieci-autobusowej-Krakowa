"""Trwały fit lokalny Optuny: kontrakt, baseline, checkpoint i jawne wznowienie."""

import argparse
import fcntl
import json
import logging
import os
import tempfile
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import yaml
from optuna.distributions import FloatDistribution
from optuna.samplers import TPESampler
from optuna.trial import TrialState

from krakbus.calib.context import CalibrationContext
from krakbus.calib.objective import FrozenObjective, freeze_objective
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes, atomic_write_parquet
from krakbus.sim.params import RouteParams, SimConfig, local_params

logger = logging.getLogger("calibrate_route")


def parameter_values(config: SimConfig) -> dict[str, float]:
    """Spłaszcza lokalne parametry modelu bez warstw poszczególnych linii.

    Args:
        config: Konfiguracja symulacji z parametrami modelu.

    Returns:
        Parametry drift.*, eta.* i loop.* w jednostkach konfiguracji.

    Raises:
        ValueError: Model ma routes; użyj RouteSpace lub CorridorSpace.
    """
    if config.model.routes:
        raise ValueError("model ma routes; użyj RouteSpace lub CorridorSpace")
    m = config.model
    return {
        **{f"drift.{k}": v for k, v in m.drift_s_per_min.items()},
        **{f"eta.{k}": v for k, v in asdict(m.eta).items()},
        **{f"loop.{k}": v for k, v in asdict(m.loop).items()},
    }


def apply_parameters(config: SimConfig, values: dict[str, float]) -> SimConfig:
    """Tworzy konfigurację z pełnym zestawem lokalnych parametrów.

    Args:
        config: Konfiguracja symulacji z parametrami modelu.
        values: Słownik lokalnych parametrów drift.*, eta.* i loop.* zgodny z
            kluczami parameter_values(config).

    Returns:
        Nowa konfiguracja z uzupełnionymi parametrami drift, eta i loop.

    Raises:
        ValueError: Niepełny lub nieznany zestaw parametrów lokalnych.
    """
    if set(values) != set(parameter_values(config)):
        raise ValueError("niepełny lub nieznany zestaw parametrów lokalnych")
    m = config.model
    return replace(
        config,
        model=replace(
            m,
            drift_s_per_min={k: values[f"drift.{k}"] for k in m.drift_s_per_min},
            eta=replace(m.eta, **{k: values[f"eta.{k}"] for k in asdict(m.eta)}),
            loop=replace(m.loop, **{k: values[f"loop.{k}"] for k in asdict(m.loop)}),
        ),
    )


def sampler_trial_seed(master_seed: int, trial_number: int) -> int:
    """Wyprowadza seed próby z pary seed nadrzędny i numer próby.

    Osobny deterministyczny strumień dla pary, bez nakładania przez sumowanie.

    Args:
        master_seed: Nieujemny nadrzędny seed samplera.
        trial_number: Numer próby liczony od zera.

    Returns:
        Seed uzyskany przez SeedSequence, bez sumowania składników.

    Raises:
        ValueError: Seedy i numery prób muszą być nieujemne.
    """
    if master_seed < 0 or trial_number < 0:
        raise ValueError("seedy i numery prób muszą być nieujemne")
    return int(np.random.SeedSequence([master_seed, trial_number]).generate_state(1)[0])


class LocalSpace:
    """Adapter płaskich parametrów lokalnych pilota kalibracji.

    Attributes:
        stage: Identyfikator etapu zapisywany w kontrakcie badania.
    """

    stage = "pilot-local"
    values = staticmethod(parameter_values)
    apply = staticmethod(apply_parameters)


class RouteSpace:
    """Przestrzeń parametrów lokalnych jednej linii z zachowaniem warstwy globalnej.

    Attributes:
        route: Identyfikator linii objętej dopasowaniem.
        stage: Identyfikator etapu kalibracji linii.
    """

    stage = "route-local"

    def __init__(self, route):
        """Ustala linię, której parametry lokalne podlegają dopasowaniu.

        Args:
            route: Identyfikator linii konwertowany na tekst.
        """
        self.route = str(route)

    def _flat(self, config):
        local = local_params(config.model, self.route)
        return replace(
            config,
            model=replace(
                config.model,
                routes={},
                drift_s_per_min=local.drift_s_per_min,
                eta=local.eta,
                loop=local.loop,
            ),
        )

    def values(self, config):
        """Odczytuje wartości parametrów aktywnych w tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.

        Returns:
            Słownik nazw i fizycznych wartości parametrów.
        """
        return parameter_values(self._flat(config))

    def apply(self, config, values):
        """Tworzy konfigurację z wartościami parametrów tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            values: Słownik lokalnych parametrów drift.*, eta.* i loop.* dla linii.

        Returns:
            Konfiguracja z zastosowanymi parametrami przestrzeni.
        """
        local = apply_parameters(self._flat(config), values).model
        return replace(
            config,
            model=replace(
                config.model,
                routes={
                    **config.model.routes,
                    self.route: RouteParams(
                        local.drift_s_per_min, local.eta, local.loop
                    ),
                },
            ),
        )


class RetrySpace(RouteSpace):
    """Uproszczona przestrzeń retry: wolne tylko wskazane parametry linii.

    Pozostałe parametry lokalne zostają na wartościach konfiguracji startowej,
    czyli warm-startu. Mniej wolnych wymiarów ułatwia dopasowanie linii, której
    pełny fit się nie powiódł.

    Attributes:
        route: Identyfikator linii objętej dopasowaniem.
        free: Nazwy wolnych parametrów w kolejności optymalizacji.
        stage: Identyfikator etapu kalibracji linii.
    """

    stage = "route-retry"

    def __init__(self, route, free):
        """Ustala linię i listę wolnych parametrów.

        Args:
            route: Identyfikator linii konwertowany na tekst.
            free: Nazwy parametrów drift.*, eta.* i loop.* zwalnianych w retry.
        """
        super().__init__(route)
        self.free = list(free)

    def values(self, config):
        """Odczytuje wartości wolnych parametrów.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.

        Returns:
            Słownik wolnych parametrów w kolejności `free`.

        Raises:
            ValueError: Nazwa spoza parametrów lokalnych linii.
        """
        full = super().values(config)
        unknown = set(self.free) - set(full)
        if unknown:
            raise ValueError(f"nieznane parametry retry: {sorted(unknown)}")
        return {name: full[name] for name in self.free}

    def apply(self, config, values):
        """Ustawia wolne parametry, zachowując ustalone z konfiguracji.

        Args:
            config: Konfiguracja startowa z ustalonymi parametrami linii.
            values: Wartości wyłącznie wolnych parametrów.

        Returns:
            Konfiguracja z pełnym zestawem parametrów lokalnych linii.

        Raises:
            ValueError: Wartość parametru spoza listy wolnych.
        """
        extra = set(values) - set(self.free)
        if extra:
            raise ValueError(f"parametry spoza przestrzeni retry: {sorted(extra)}")
        return super().apply(config, {**super().values(config), **values})


@contextmanager
def exclusive_run(path: Path):
    """Chroni katalog eksperymentu nieblokującą blokadą procesu.

    Args:
        path: Katalog eksperymentu, którego sąsiedni plik .lock ma być zablokowany.

    Yields:
        None: Okres posiadania blokady, zwalnianej także po wyjątku.

    Raises:
        ValueError: Eksperyment jest już uruchomiony.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with (path.parent / ("." + path.name + ".lock")).open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("eksperyment jest już uruchomiony") from exc
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def _export(study, output, context, objective, baseline_value, space):
    rows = [
        {
            "number": t.number,
            "state": t.state.name,
            "value": t.value,
            "params": json.dumps(t.params, sort_keys=True),
            "details": json.dumps(t.user_attrs),
        }
        for t in study.trials
    ]
    atomic_write_parquet(pd.DataFrame(rows), output / "trials.parquet")
    # Zwycięża najmniejsza odległość na treningu; valid nie uczestniczy w wyborze.
    best = study.best_trial
    fitted = space.apply(context.sim_config, best.params)
    cfg = {
        "scopes": context.sim_config.scopes,
        "periods": context.sim_config.model.periods,
        "model": asdict(fitted.model),
        "boundary": fitted.boundary,
        "seed": fitted.seed,
        "calibration": {
            "stage": space.stage,
            "best_trial": best.number,
            "value": best.value,
        },
    }
    cfg["model"].pop("periods")
    # YAML tuple zamieniamy na sekwencje bez tagów specyficznych dla Pythona.
    cfg = json.loads(json.dumps(cfg))
    atomic_write_bytes(
        output / "best.yaml", yaml.safe_dump(cfg, sort_keys=False).encode()
    )
    result = {
        "n_trials": len(rows),
        "best_trial": best.number,
        "best_value": best.value,
        "baseline_value": baseline_value,
        "improvement": baseline_value - best.value,
    }
    atomic_write_bytes(output / "result.json", json.dumps(result, indent=2).encode())
    return result


def fit_study(
    context,
    objective: FrozenObjective,
    settings: dict,
    contract: dict,
    output: Path,
    trials: int,
    *,
    resume: bool,
    space=None,
) -> dict:
    """Dopasowuje parametry Optuną z trwałą historią i zamrożonym celem.

    Args:
        context: Kontekst z utrwalonym wsparciem, sieciami i warunkami brzegowymi.
        objective: Funkcja celu z referencją, skalami i wagami zamrożonymi na calib.
        settings: Ustawienia statystyk lub eksperymentu dla danego etapu.
        contract: Utrwalony kontrakt danych, kodu i ustawień dopasowania.
        output: Katalog docelowy artefaktów.
        trials: Łączny budżet prób, obejmujący baseline.
        resume: Czy jawnie wznowić zgodny, wcześniej przygotowany eksperyment.
        space: Przestrzeń udostępniająca odczyt i zastosowanie parametrów.

    Returns:
        Wynik najlepszego trialu, baseline, poprawa i liczba prób.

    Raises:
        ValueError: Budżet obejmuje co najmniej baseline; katalog istnieje; wymagane
            jawne --resume; brak przygotowanego eksperymentu do resume; bounds muszą
            pokrywać dokładnie parametry lokalne; niepoprawne bounds wskazanego
            elementu; baseline poza bounds wskazanego elementu; budżet mniejszy od
            zapisanej liczby trialów; model routes wymaga jawnej przestrzeni
            dopasowania; zmieniony kontrakt; wymagany nowy eksperyment; zmieniony
            kontrakt objective.
    """
    if space is None:
        if context.sim_config.model.routes:
            routes = getattr(context, "routes", [])
            if len(routes) != 1:
                raise ValueError("model routes wymaga jawnej przestrzeni dopasowania")
            space = RouteSpace(routes[0])
        else:
            space = LocalSpace()
    if trials < 1:
        raise ValueError("budżet obejmuje co najmniej baseline")
    if output.exists() and not resume:
        raise ValueError("katalog istnieje; wymagane jawne --resume")
    if resume and not (output / "prepared/snapshot.json").exists():
        raise ValueError("brak przygotowanego eksperymentu do resume")
    expected = json.loads(json.dumps({"contract": contract, "settings": settings}))
    base = space.values(context.sim_config)
    if set(base) != set(settings["bounds"]):
        raise ValueError("bounds muszą pokrywać dokładnie parametry lokalne")
    distributions = {}
    for name, b in sorted(settings["bounds"].items()):
        if not np.isfinite([b["low"], b["high"]]).all() or not b["low"] < b["high"]:
            raise ValueError(f"niepoprawne bounds {name}")
        if not b["low"] <= base[name] <= b["high"]:
            raise ValueError(f"baseline poza bounds {name}")
        distributions[name] = FloatDistribution(
            float(b["low"]), float(b["high"]), log=b.get("log", False)
        )
    with exclusive_run(output):
        if resume:
            stored = verify_snapshot(output / "prepared")
            if stored["metadata"] != expected:
                raise ValueError("zmieniony kontrakt; wymagany nowy eksperyment")
            frozen = pd.read_parquet(output / "prepared/objective.parquet").set_index(
                "feature"
            )
            if not objective.features.rename_axis("feature").equals(frozen):
                raise ValueError("zmieniony kontrakt objective")
            baseline = pd.read_parquet(output / "prepared/baseline.parquet").set_index(
                "feature"
            )
        else:
            baseline = context.evaluate(context.sim_config, settings["seeds"])
            objective.distance(baseline)
            with tempfile.TemporaryDirectory(
                prefix=f".{output.name}-initializing-", dir=output.parent
            ) as staging:
                create_snapshot(
                    Path(staging),
                    "prepared",
                    expected,
                    {
                        "objective.parquet": objective.features.rename_axis(
                            "feature"
                        ).reset_index(),
                        "excluded.parquet": (
                            objective.excluded
                            if objective.excluded is not None
                            else pd.DataFrame()
                        )
                        .rename_axis("feature")
                        .reset_index(),
                        "baseline.parquet": baseline.rename_axis(
                            "feature"
                        ).reset_index(),
                    },
                    {},
                )
                os.rename(staging, output)
        baseline_value = objective.distance(baseline)
        optuna.logging.set_verbosity(optuna.logging.WARNING)
        study = optuna.create_study(
            storage=f"sqlite:///{(output / 'study.sqlite3').resolve()}",
            study_name="pilot",
            direction="minimize",
            load_if_exists=True,
        )
        if not study.trials:
            study.add_trial(
                optuna.trial.create_trial(
                    params=base,
                    distributions=distributions,
                    value=baseline_value,
                    user_attrs={"kind": "baseline"},
                )
            )
        # Wyłączny lock potwierdza, że RUNNING pochodzą z przerwanego poprzedniego procesu.
        for trial in study.get_trials(states=(TrialState.RUNNING,)):
            study.tell(trial.number, state=TrialState.FAIL)
        if trials < len(study.trials):
            raise ValueError("budżet mniejszy od zapisanej liczby trialów")
        # Seed zależy od numeru próby, więc wznowienie nie wymaga stanu generatora TPE.
        while len(study.trials) < trials:
            number = len(study.trials)
            study.sampler = TPESampler(
                seed=sampler_trial_seed(settings["sampler_seed"], number),
                n_startup_trials=settings["startup_trials"],
            )
            trial = study.ask()
            values = {
                name: trial.suggest_float(name, d.low, d.high, log=d.log)
                for name, d in distributions.items()
            }
            try:
                simulated = context.evaluate(
                    space.apply(context.sim_config, values), settings["seeds"]
                )
                loss = objective.distance(simulated)
            except ValueError as exc:
                trial.set_user_attr("invalid", str(exc))
                study.tell(trial, state=TrialState.FAIL)
                logger.warning("trial %d niepoprawny: %s", trial.number, exc)
            else:
                study.tell(trial, loss)
                logger.info(
                    "trial %d/%d: d=%.4f, best=%.4f",
                    trial.number + 1,
                    trials,
                    loss,
                    study.best_value,
                )
            _export(study, output, context, objective, baseline_value, space)
        # Oceniane na tych samych replikacjach; baseline jest jednym z trialów.
        result = _export(study, output, context, objective, baseline_value, space)
        best_summary = context.evaluate(
            space.apply(context.sim_config, study.best_params), settings["seeds"]
        )
        comparison = objective.features.copy().rename(columns={"value": "observed"})
        comparison["baseline"] = baseline.value.reindex(comparison.index)
        comparison["fitted"] = best_summary.value.reindex(comparison.index)
        comparison["baseline_error"] = (
            comparison.baseline - comparison.observed
        ).abs() / comparison.scale
        comparison["fitted_error"] = (
            comparison.fitted - comparison.observed
        ).abs() / comparison.scale
        atomic_write_parquet(comparison.reset_index(), output / "comparison.parquet")
        logger.info("wynik %s: %s", output, result)
        return result


def main(argv: list[str] | None = None) -> None:
    """Uruchamia interfejs CLI: Trwały fit lokalny Optuny: kontrakt, baseline, checkpoint i jawne wznowienie.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--route", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument(
        "--trials",
        type=int,
        help="łączny budżet, razem z baseline i nieudanymi trialami",
    )
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    cfg = yaml.safe_load(args.config.read_text())["calibration"]["fit"]
    budget = cfg.pop("default_trials") if args.trials is None else args.trials
    cfg.pop("default_trials", None)
    context = CalibrationContext.load(args.snapshot, [args.route])
    space = RouteSpace(args.route)
    context.sim_config = space.apply(
        context.sim_config, space.values(context.sim_config)
    )
    contract = {
        "schema_version": 1,
        "route": args.route,
        "parameter_space": "route",
        "sampler_seed_scheme": "SeedSequence[master_seed,trial_number]",
        "snapshot_sha256": sha256(args.snapshot / "snapshot.json"),
        "day_seed_scheme": "SeedSequence[replication_seed,YYYYMMDD]",
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src").rglob("*.py"))
        },
        "versions": {
            "optuna": optuna.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
        "sim_config": asdict(context.sim_config),
    }
    if args.resume:
        verify_snapshot(args.output / "prepared")
        features = pd.read_parquet(
            args.output / "prepared/objective.parquet"
        ).set_index("feature")
        excluded = pd.read_parquet(args.output / "prepared/excluded.parquet").set_index(
            "feature"
        )
        objective = FrozenObjective(features, excluded)
    else:
        logger.info("ustalanie skal z %d dni calib", len(context.networks))
        objective = freeze_objective(
            context.support,
            n_bootstrap=cfg["bootstrap_replicates"],
            seed=cfg["bootstrap_seed"],
            min_valid_fraction=cfg["bootstrap_min_valid_fraction"],
            scale_floors=cfg["scale_floors"],
            family_weights=cfg["family_weights"],
        )
    fit_study(
        context,
        objective,
        cfg,
        contract,
        args.output,
        budget,
        resume=args.resume,
        space=space,
    )


if __name__ == "__main__":
    main()
