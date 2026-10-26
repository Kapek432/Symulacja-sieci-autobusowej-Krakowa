"""Kontekst kalibracji ładowany raz na job, bez I/O wewnątrz trialów."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import load_network, load_support, verify_snapshot
from krakbus.calib.summary import Support, summarize
from krakbus.sim.network import Network
from krakbus.sim.params import SimConfig, load_sim_config
from krakbus.sim.run import simulate


def select_support(
    support: Support, selected: pd.DataFrame, routes: list[str]
) -> Support:
    """Ogranicza wsparcie do wybranych kursów i linii.

    Args:
        support: Ustalone wsparcie obserwacji, odcinków i pętli.
        selected: Tabela wybranych par service_date/trip_id.
        routes: Identyfikatory wybranych linii.

    Returns:
        Wsparcie z pętlami, których oba kursy należą do wyboru.
    """
    selected = selected[["service_date", "trip_id"]].drop_duplicates()
    loops = support.loops.merge(selected, on=["service_date", "trip_id"])
    loops = loops.merge(
        selected.rename(columns={"trip_id": "next_trip_id"}),
        on=["service_date", "next_trip_id"],
    )
    return Support(
        support.observed.merge(selected, on=["service_date", "trip_id"]),
        support.segments.loc[support.segments.route_id.isin(routes)].copy(),
        loops,
        support.settings,
        support.coverage,
    )


@dataclass
class CalibrationContext:
    """Wczytane wejścia wielokrotnych ocen modelu na jednej partycji.

    Attributes:
        support: Stałe wsparcie statystyk.
        networks: Sieci GTFS indeksowane datą obsługi.
        end_delays: Opóźnienia końcowe poprzedników w sekundach, według daty.
        sim_config: Bazowa konfiguracja symulacji.
        routes: Wybrane identyfikatory linii.
    """

    support: Support
    networks: dict[str, Network]
    end_delays: dict[str, pd.Series | None]
    sim_config: SimConfig
    routes: list[str]

    @classmethod
    def load(cls, path: Path, routes: list[str], *, partition: str = "calib"):
        """Odtwarza kontekst wybranych linii z właściwej partycji migawki.

        Args:
            path: Ścieżka wejściowego lub chronionego artefaktu.
            routes: Identyfikatory wybranych linii.
            partition: Partycja migawki: calib albo valid.

        Returns:
            Kontekst z sieciami dziennymi i utrwalonymi warunkami brzegowymi.

        Raises:
            ValueError: Niezgodny partition migawki; linie poza zakresem migawki; brak
                wsparcia odcinków wybranych linii.
        """
        meta = verify_snapshot(path)["metadata"]
        if (
            partition not in ("calib", "valid")
            or meta.get("partition", "calib") != partition
        ):
            raise ValueError("niezgodny partition migawki")
        if not routes or set(routes) - set(meta["routes"]):
            raise ValueError("linie poza zakresem migawki")
        networks = {day: load_network(path, day) for day in meta["split"][partition]}
        selected = pd.concat(
            [
                net.trips.loc[net.trips.route_id.astype(str).isin(routes)]
                .reset_index()[["trip_id"]]
                .assign(service_date=day)
                for day, net in networks.items()
            ]
        )
        support = select_support(load_support(path), selected, routes)
        if support.segments.empty:
            raise ValueError("brak wsparcia odcinków wybranych linii")
        boundary = pd.read_parquet(path / "boundary.parquet")
        ends = {
            day: boundary.loc[boundary.service_date.eq(day)]
            .set_index("trip_id")
            .arr_delay_s
            for day in networks
        }
        return cls(support, networks, ends, load_sim_config(path / "sim.yaml"), routes)

    @staticmethod
    def day_seed(seed: int, day: str) -> int:
        """Wyprowadza seed dnia z seedu replikacji i daty kalendarzowej.

        Args:
            seed: Nieujemny seed generatora losowego.
            day: Data obsługi YYYY-MM-DD.

        Returns:
            Seed SeedSequence dla pary replikacja i data YYYY-MM-DD.
        """
        # Data jest składnikiem sekwencji, więc kolejność iterowania po dniach nie zmienia strumienia.
        return int(
            np.random.SeedSequence([seed, int(day.replace("-", ""))]).generate_state(1)[
                0
            ]
        )

    def evaluate(self, config: SimConfig, seeds: list[int]) -> pd.DataFrame:
        """Symuluje replikacje gamma=0 i uśrednia statystyki na stałym wsparciu.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            seeds: Różne nieujemne seedy replikacji symulacji.

        Returns:
            Tabela statystyk ze średnią value; NaN replikacji propaguje się do wyniku.

        Raises:
            ValueError: Wymagane różne, nieujemne seedy; pilot fast wymaga gamma=0.
        """
        if not seeds or len(set(seeds)) != len(seeds) or any(s < 0 for s in seeds):
            raise ValueError("wymagane różne, nieujemne seedy")
        if config.model.gamma != 0:
            raise ValueError("pilot fast wymaga gamma=0")
        replications = []
        for seed in seeds:
            events = []
            for day, network in self.networks.items():
                simulated, _ = simulate(
                    network,
                    config,
                    self.routes,
                    "calibration",
                    self.day_seed(seed, day),
                    "fast",
                    self.end_delays[day],
                )
                events.append(simulated)
            replications.append(
                summarize(
                    pd.concat(events, ignore_index=True), self.support, source="sim"
                )
            )
        result = replications[0].copy()
        # Bez pandas skipna: utrata cechy w jednej replice unieważnia średnią tej cechy.
        # Średnia zmniejsza szum Monte Carlo, lecz nie opisuje niepewności parametrów.
        result["value"] = np.mean(
            [r.value.reindex(result.index).to_numpy() for r in replications], axis=0
        )
        return result
