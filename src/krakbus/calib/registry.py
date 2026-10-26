"""Warstwy global → grupa → linia, z niezależnym trybem leave-line-out."""

import math
from dataclasses import dataclass, replace
from pathlib import Path

import yaml

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.sim.params import _route, load_sim_config


@dataclass(frozen=True)
class ModelRegistry:
    """Rejestr zamrożonych warstw globalnej, grupowej i lokalnych.

    Attributes:
        root: Katalog plików modeli.
        base: Konfiguracja warstwy globalnej bez parametrów linii.
        groups: Parametry lokalne poszczególnych grup.
        assignments: Przypisania linii do grup.
        training_routes: Linie użyte do dopasowania warstw.
        excluded_routes: Linie chronione przed użyciem w treningu.
        hashes: Skróty SHA-256 warstw global.yaml i groups.yaml.
    """

    root: Path
    base: object
    groups: dict
    assignments: dict
    training_routes: tuple
    excluded_routes: tuple
    hashes: dict

    @classmethod
    def load(cls, root):
        """Wczytuje warstwy globalną i grupową oraz weryfikuje role linii.

        Args:
            root: Katalog główny migawki lub warstw modeli.

        Returns:
            Rejestr modeli z identyfikatorami treningu i skrótami warstw.

        Raises:
            ValueError: Nieznany schemat grup; linia walidacyjna w treningu lub
                niespójne role; niepoprawna warstwa globalna; wymagana jawna grupa
                fallback pooled.
        """
        root = Path(root)
        base = load_sim_config(root / "global.yaml")
        global_raw = yaml.safe_load((root / "global.yaml").read_text())
        raw = yaml.safe_load((root / "groups.yaml").read_text())
        if raw["schema_version"] != 1:
            raise ValueError("nieznany schemat grup")
        roles = global_raw["calibration"]
        grouping = raw["grouping"]
        training = set(map(str, roles["training_routes"]))
        excluded = set(map(str, roles["excluded_routes"]))
        if (
            not training
            or training & excluded
            or set(map(str, grouping["training_routes"])) != training
            or set(map(str, grouping["excluded_routes"])) != excluded
        ):
            raise ValueError("linia walidacyjna w treningu lub niespójne role")
        m = base.model
        if (
            not all(
                math.isfinite(v)
                for v in [m.u.sigma_s, m.u.rho, m.day_effect_sd_s, m.gamma]
            )
            or m.u.sigma_s < 0
            or not 0 <= m.u.rho < 1
            or m.day_effect_sd_s < 0
            or m.gamma < 0
        ):
            raise ValueError("niepoprawna warstwa globalna")
        groups = {
            str(name): _route(local, m.periods) for name, local in raw["groups"].items()
        }
        if "pooled" not in groups:
            raise ValueError("wymagana jawna grupa fallback pooled")
        return cls(
            root,
            replace(base, model=replace(m, routes={})),
            groups,
            {str(r): str(g) for r, g in grouping["assignments"].items()},
            tuple(sorted(training)),
            tuple(sorted(excluded)),
            {name: sha256(root / name) for name in ["global.yaml", "groups.yaml"]},
        )

    def resolve(self, routes, *, leave_line_out=False):
        """Składa model z warstw globalnej, grupowej i dostępnej warstwy linii.

        Args:
            routes: Identyfikatory wybranych linii.
            leave_line_out: Czy pominąć warstwy pojedynczych linii podczas prognoz poza
                próbą.

        Returns:
            Konfiguracja wybranych linii i słownik pochodzenia parametrów.

        Raises:
            ValueError: Niepoprawny identyfikator linii; niespójna linia w rejestrze.
        """
        selected, origins = {}, {}
        for route in map(str, routes):
            if not route or "/" in route or "\\" in route or route in [".", ".."]:
                raise ValueError("niepoprawny identyfikator linii")
            group = self.assignments.get(route, "pooled")
            if group not in self.groups:
                group = "pooled"
            selected[route] = self.groups[group]
            origins[route] = "group:" + group
            file = self.root / "routes" / f"{route}.yaml"
            # Ocena wyłączonej linii używa grupy, nawet gdy plik lokalny już istnieje.
            if not leave_line_out and file.exists():
                raw = yaml.safe_load(file.read_text())
                if str(raw["route_id"]) != route:
                    raise ValueError("niespójna linia w rejestrze")
                selected[route] = _route(raw["params"], self.base.model.periods)
                origins[route] = "route"
        return replace(
            self.base, model=replace(self.base.model, routes=selected)
        ), origins


def require_loo_freeze(registry, routes):
    """Weryfikuje zamrożenie prognoz przed kalibracją linii wyłączonych.

    Args:
        registry: Rejestr zamrożonych warstw globalnej, grupowej i lokalnych.
        routes: Identyfikatory wybranych linii.

    Raises:
        ValueError: Najpierw zamroź leave-line-out przed kalibracją linii walidacyjnej;
            niezgodne zamrożenie leave-line-out; zmienione wyniki leave-line-out; wyniki
            leave-line-out nie pokrywają modelu/linii.
    """
    protected = set(map(str, routes)) & set(registry.excluded_routes)
    if not protected:
        return
    file = registry.root / "loo_freeze.yaml"
    if not file.exists():
        raise ValueError(
            "najpierw zamroź leave-line-out przed kalibracją linii walidacyjnej"
        )
    record = yaml.safe_load(file.read_text())
    if (
        not record.get("lol_frozen")
        or record["model_hashes"] != registry.hashes
        or protected - set(map(str, record["routes"]))
    ):
        raise ValueError("niezgodne zamrożenie leave-line-out")
    output = Path(record["artifact"])
    verify_snapshot(output)
    if sha256(output / "snapshot.json") != record["artifact_sha256"]:
        raise ValueError("zmienione wyniki leave-line-out")
    meta = verify_snapshot(output)["metadata"]
    if meta["model_hashes"] != registry.hashes or protected - set(meta["routes"]):
        raise ValueError("wyniki leave-line-out nie pokrywają modelu/linii")
