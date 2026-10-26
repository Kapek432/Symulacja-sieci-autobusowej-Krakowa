"""Warunkowe dopasowanie gamma przy jawnie ustalonych parametrach nuisance."""

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from krakbus.calib.summary import summarize
from krakbus.sim.interactions import simulate_with_interactions


@dataclass(frozen=True)
class GammaSpace:
    """Warunkowa przestrzeń gamma przy ustalonych pozostałych parametrach.

    Attributes:
        stage: Identyfikator roboczego etapu dopasowania gamma.
    """

    stage = "conditional-gamma-provisional"

    def values(self, config):
        """Odczytuje wartości parametrów aktywnych w tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.

        Returns:
            Słownik nazw i fizycznych wartości parametrów.
        """
        return {"gamma": config.model.gamma}

    def apply(self, config, values):
        """Tworzy konfigurację z wartościami parametrów tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            values: Słownik zawierający wyłącznie skończoną wartość gamma.

        Returns:
            Konfiguracja z zastosowanymi parametrami przestrzeni.

        Raises:
            ValueError: Wymagane wyłącznie skończone gamma.
        """
        if set(values) != {"gamma"} or not np.isfinite(values["gamma"]):
            raise ValueError("wymagane wyłącznie skończone gamma")
        return replace(
            config, model=replace(config.model, gamma=float(values["gamma"]))
        )


class InteractionContext:
    """Adapter kontekstu do oceny modelu z interakcjami przystankowymi.

    Attributes:
        base: Bazowy kontekst z sieciami, wsparciem i warunkami brzegowymi.
        policy: Polityka interakcji i blokowania.
        last_diagnostics: Diagnostyka ostatniej oceny według dnia i replikacji.
    """

    def __init__(self, base, policy):
        """Wiąże bazowy kontekst z polityką interakcji i pustą diagnostyką.

        Args:
            base: Kontekst z sieciami, wsparciem i warunkami brzegowymi.
            policy: Polityka interakcji i blokowania.
        """
        self.base = base
        self.policy = policy
        self.last_diagnostics = pd.DataFrame()

    @property
    def sim_config(self):
        """Udostępnia konfigurację bazowego kontekstu.

        Returns:
            Bazowa konfiguracja symulacji.
        """
        return self.base.sim_config

    @sim_config.setter
    def sim_config(self, value):
        """Ustawia konfigurację bazowego kontekstu.

        Args:
            value: Konfiguracja symulacji przekazywana do kontekstu bazowego.
        """
        self.base.sim_config = value

    @property
    def routes(self):
        """Udostępnia linie bazowego kontekstu.

        Returns:
            Lista identyfikatorów linii.
        """
        return self.base.routes

    @property
    def networks(self):
        """Udostępnia dzienne sieci bazowego kontekstu.

        Returns:
            Mapowanie dat na sieci GTFS.
        """
        return self.base.networks

    def evaluate(self, config, seeds):
        """Ocenia model interakcji, wybierając silnik według gamma i blokowania.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            seeds: Różne nieujemne seedy replikacji symulacji.

        Returns:
            Średnie statystyki replikacji na wspólnym wsparciu.
        """
        engine = (
            "fast"
            if config.model.gamma == 0 and self.policy.blocking_gain == 0
            else "simpy"
        )
        return self.evaluate_engine(config, seeds, engine)

    def evaluate_engine(self, config, seeds, engine):
        """Ocenia replikacje wybranym silnikiem i zapisuje diagnostykę w kontekście.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            seeds: Różne nieujemne seedy replikacji symulacji.
            engine: Silnik symulacji fast albo simpy.

        Returns:
            Statystyki z uśrednioną kolumną value i metadanymi wspólnego wsparcia.

        Raises:
            ValueError: Wymagane unikalne nieujemne seedy; niezgodne wsparcie replikacji
                interakcji.
        """
        if not seeds or len(set(seeds)) != len(seeds) or any(s < 0 for s in seeds):
            raise ValueError("wymagane unikalne nieujemne seedy")
        replications, diagnostics = [], []
        for seed in seeds:
            frames = []
            for day, net in self.base.networks.items():
                events, meta = simulate_with_interactions(
                    net,
                    config,
                    self.routes,
                    self.base.day_seed(seed, day),
                    self.base.end_delays[day],
                    self.policy,
                    engine=engine,
                )
                frames.append(events)
                diagnostics.append(
                    {
                        "day": day,
                        "replication_seed": seed,
                        "engine": engine,
                        "events": len(events),
                        "queued_stops": meta["queued_stops"],
                        "clock_clamps": meta["clock_clamps"],
                        "max_clock_clamp_s": meta.get("max_clock_clamp_s"),
                    }
                )
            replications.append(
                summarize(
                    pd.concat(frames, ignore_index=True),
                    self.base.support,
                    source="sim",
                )
            )
        result = replications[0].copy()
        if any(
            not r.drop(columns="value").equals(result.drop(columns="value"))
            for r in replications
        ):
            raise ValueError("niezgodne wsparcie replikacji interakcji")
        result["value"] = np.mean([r.value.to_numpy() for r in replications], axis=0)
        self.last_diagnostics = pd.DataFrame(diagnostics)
        return result
