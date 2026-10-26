"""Wspólna przestrzeń u/e_d oraz niezależnych lokalnych parametrów linii."""

from dataclasses import asdict, dataclass, replace

from krakbus.calib.fit import apply_parameters, parameter_values
from krakbus.sim.params import RouteParams, SimConfig, local_params


@dataclass(frozen=True)
class CorridorSpace:
    """Wspólne parametry u i efektu dnia oraz lokalne parametry linii korytarza.

    Attributes:
        routes: Co najmniej dwa różne identyfikatory linii.
        stage: Identyfikator roboczego etapu dopasowania korytarza.
    """

    routes: tuple[str, ...]
    stage = "corridor-joint-provisional"

    def __post_init__(self):
        """Sprawdza, czy korytarz zawiera co najmniej dwie różne linie.

        Raises:
            ValueError: Zbyt mało linii lub powtórzone identyfikatory.
        """
        if len(self.routes) < 2 or len(set(self.routes)) != len(self.routes):
            raise ValueError("korytarz wymaga co najmniej dwóch różnych linii")

    @staticmethod
    def _local_config(config, route):
        local = local_params(config.model, route)
        return replace(
            config,
            model=replace(
                config.model,
                drift_s_per_min=local.drift_s_per_min,
                eta=local.eta,
                loop=local.loop,
                routes={},
            ),
        )

    def values(self, config: SimConfig) -> dict[str, float]:
        """Odczytuje wartości parametrów aktywnych w tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.

        Returns:
            Słownik nazw i fizycznych wartości parametrów.
        """
        values = {}
        for route in self.routes:
            values |= {
                f"route.{route}.{k}": v
                for k, v in parameter_values(self._local_config(config, route)).items()
            }
        values |= {
            "u.sigma_s": config.model.u.sigma_s,
            "u.rho": config.model.u.rho,
            "day_effect_sd_s": config.model.day_effect_sd_s,
        }
        return values

    def apply(self, config: SimConfig, values: dict[str, float]) -> SimConfig:
        """Tworzy konfigurację z wartościami parametrów tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            values: Słownik parametrów route.<linia>.*, u.sigma_s, u.rho i
                day_effect_sd_s, z kluczami zgodnymi z self.values(config).

        Returns:
            Konfiguracja z zastosowanymi parametrami przestrzeni.

        Raises:
            ValueError: Niepełna przestrzeń parametrów korytarza.
        """
        if set(values) != set(self.values(config)):
            raise ValueError("niepełna przestrzeń parametrów korytarza")
        local_models = dict(config.model.routes)
        for route in self.routes:
            local_config = self._local_config(config, route)
            local_values = {
                k: values[f"route.{route}.{k}"] for k in parameter_values(local_config)
            }
            local = apply_parameters(local_config, local_values).model
            local_models[route] = RouteParams(
                local.drift_s_per_min, local.eta, local.loop
            )
        return replace(
            config,
            model=replace(
                config.model,
                routes=local_models,
                u=replace(
                    config.model.u, sigma_s=values["u.sigma_s"], rho=values["u.rho"]
                ),
                day_effect_sd_s=values["day_effect_sd_s"],
            ),
        )


def export_layers(output, config, routes):
    """Zapisuje roboczą warstwę globalną i warstwy linii wraz z pochodzeniem.

    Warstwy robocze; nie publikujemy ich jako ukończonego modelu globalnego.

    Args:
        output: Katalog docelowy artefaktów.
        config: Konfiguracja symulacji z parametrami modelu.
        routes: Identyfikatory wybranych linii.
    """
    import json
    from dataclasses import asdict

    import yaml

    from krakbus.calib.snapshot import sha256
    from krakbus.observed.manifest import atomic_write_bytes

    provenance = {
        "status": "provisional",
        "prepared_sha256": sha256(output / "prepared/snapshot.json"),
        "best_sha256": sha256(output / "best.yaml"),
    }
    global_layer = {
        **provenance,
        "u": asdict(config.model.u),
        "day_effect_sd_s": config.model.day_effect_sd_s,
        "gamma": config.model.gamma,
    }
    atomic_write_bytes(
        output / "layers/global.yaml", yaml.safe_dump(global_layer).encode()
    )
    for route in routes:
        layer = {**provenance, "route_id": route, **asdict(config.model.routes[route])}
        atomic_write_bytes(
            output / f"layers/routes/{route}.yaml",
            yaml.safe_dump(json.loads(json.dumps(layer))).encode(),
        )


def main(argv=None):
    """Uruchamia interfejs CLI: Wspólna przestrzeń u/e_d oraz niezależnych lokalnych parametrów linii.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.

    Raises:
        ValueError: Brak aktywnych cech wspólnych u; fit korytarza nieidentyfikowalny;
            warm-start: wymagane różne ROUTE=BEST_YAML należące do korytarza.
    """
    import argparse
    import logging
    from copy import deepcopy
    from pathlib import Path

    import numpy as np
    import optuna
    import pandas as pd
    import yaml

    from krakbus.calib.context import CalibrationContext
    from krakbus.calib.fit import fit_study
    from krakbus.calib.objective import FrozenObjective, freeze_objective
    from krakbus.calib.snapshot import sha256, verify_snapshot
    from krakbus.config import DEFAULT_CONFIG, ROOT
    from krakbus.logger import setup_logging
    from krakbus.sim.params import load_sim_config

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--routes", nargs="+")
    parser.add_argument(
        "--warm-start", nargs="*", default=[], metavar="ROUTE=BEST_YAML"
    )
    parser.add_argument("--trials", type=int)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    log = logging.getLogger("calibrate_corridor")
    raw = yaml.safe_load(args.config.read_text())["calibration"]
    options = raw["corridor"]
    routes = tuple(sorted(args.routes or options["routes"]))
    space = CorridorSpace(routes)
    context = CalibrationContext.load(args.snapshot, list(routes))
    base = space.apply(context.sim_config, space.values(context.sim_config))
    warm = {}
    for item in args.warm_start:
        route, separator, path_str = item.partition("=")
        if not separator or route not in routes or route in warm:
            raise ValueError(
                "warm-start: wymagane różne ROUTE=BEST_YAML należące do korytarza"
            )
        path = Path(path_str)
        source = load_sim_config(path)
        local = local_params(source.model, route)
        base = replace(
            base,
            model=replace(
                base.model,
                routes={
                    **base.model.routes,
                    route: RouteParams(
                        dict(local.drift_s_per_min), local.eta, local.loop
                    ),
                },
            ),
        )
        warm[route] = {
            "sha256": sha256(path),
            "parameters": asdict(base.model.routes[route]),
        }
    context.sim_config = base
    settings = deepcopy(raw["fit"])
    settings.pop("default_trials")
    settings["sampler_seed"] = options["sampler_seed"]
    settings["bounds"] = {
        f"route.{route}.{k}": v
        for route in routes
        for k, v in raw["fit"]["bounds"].items()
    }
    settings["bounds"] |= deepcopy(options["global_bounds"])
    contract = {
        "schema_version": 1,
        "stage": space.stage,
        "sampler_seed_scheme": "SeedSequence[master_seed,trial_number]",
        "routes": list(routes),
        "snapshot_sha256": sha256(args.snapshot / "snapshot.json"),
        "day_seed_scheme": "SeedSequence[replication_seed,YYYYMMDD]",
        "warm_starts": warm,
        "sim_config": asdict(base),
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src").rglob("*.py"))
        },
        "versions": {
            "optuna": optuna.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
    }
    if args.resume:
        verify_snapshot(args.output / "prepared")
        objective = FrozenObjective(
            pd.read_parquet(args.output / "prepared/objective.parquet").set_index(
                "feature"
            ),
            pd.read_parquet(args.output / "prepared/excluded.parquet").set_index(
                "feature"
            ),
        )
    else:
        log.info(
            "przygotowanie S korytarza %s na %d dniach calib",
            routes,
            len(context.networks),
        )
        objective = freeze_objective(
            context.support,
            n_bootstrap=settings["bootstrap_replicates"],
            seed=settings["bootstrap_seed"],
            min_valid_fraction=settings["bootstrap_min_valid_fraction"],
            scale_floors=settings["scale_floors"],
            family_weights=settings["family_weights"],
        )
    u_keys = objective.features.index.str.startswith("u/")
    # Bez cech wspólnych między liniami brak bezpośredniego celu dla parametrów składnika u.
    if not u_keys.any():
        raise ValueError(
            "brak aktywnych cech wspólnych u; fit korytarza nieidentyfikowalny"
        )
    log.info(
        "aktywne cechy: %d, w tym u: %d; parametry: %d",
        len(objective.features),
        int(u_keys.sum()),
        len(space.values(base)),
    )
    budget = options["default_trials"] if args.trials is None else args.trials
    fit_study(
        context,
        objective,
        settings,
        contract,
        args.output,
        budget,
        resume=args.resume,
        space=space,
    )
    export_layers(args.output, load_sim_config(args.output / "best.yaml"), routes)
