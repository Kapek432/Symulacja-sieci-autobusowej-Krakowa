"""Warunkowe dopasowanie gamma przy jawnie ustalonych parametrach nuisance."""

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from krakbus.calib.summary import summarize
from krakbus.sim.interactions import simulate_with_interactions


@dataclass(frozen=True)
class GammaSpace:
    stage = "conditional-gamma-provisional"

    def values(self, config):
        return {"gamma": config.model.gamma}

    def apply(self, config, values):
        if set(values) != {"gamma"} or not np.isfinite(values["gamma"]):
            raise ValueError("wymagane wyłącznie skończone gamma")
        return replace(
            config, model=replace(config.model, gamma=float(values["gamma"]))
        )


class InteractionContext:
    def __init__(self, base, policy):
        self.base = base
        self.policy = policy
        self.last_diagnostics = pd.DataFrame()

    @property
    def sim_config(self):
        return self.base.sim_config

    @sim_config.setter
    def sim_config(self, value):
        self.base.sim_config = value

    @property
    def routes(self):
        return self.base.routes

    @property
    def networks(self):
        return self.base.networks

    def evaluate(self, config, seeds):
        engine = (
            "fast"
            if config.model.gamma == 0 and self.policy.blocking_gain == 0
            else "simpy"
        )
        return self.evaluate_engine(config, seeds, engine)

    def evaluate_engine(self, config, seeds, engine):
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
