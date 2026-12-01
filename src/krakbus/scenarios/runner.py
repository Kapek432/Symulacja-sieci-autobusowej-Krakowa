"""Atomowe pary realizacji, identyfikacja wejść i kontrolowane wznowienie."""

import hashlib
import json
import logging
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.inputs import load_scenario_inputs
from krakbus.scenarios.interventions import apply_variant, simulate_pair_artifacts
from krakbus.scenarios.protocol import replication_seeds
from krakbus.scenarios.shocks import shock_exposure
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

logger = logging.getLogger(__name__)


def protocol_record(protocol):
    """Tworzy serializowalny zapis protokołu zgodny z historycznymi manifestami.

    Args:
        protocol: Protokół złożony z dataclasses i ścieżek.

    Returns:
        Słownik zgodny z JSON; pomija nieużywane pola impact, frequency, shocks
        i domyślną referencję baseline dla zgodności wcześniejszych eksperymentów.
    """
    result = json.loads(json.dumps(asdict(protocol), default=str, allow_nan=False))
    # Zachowujemy zgodność odczytu wcześniejszych manifestów po rozszerzeniu protokołu.
    if not any(v["shocks"] for v in result["variants"]):
        result.pop("impact")
    if result.get("references") == ["baseline"]:
        result.pop("references")
    if not result.get("frozen_model"):
        result.pop("frozen_model", None)
    for variant in result["variants"]:
        for key in ("holding", "priority"):
            if not variant.get(key):
                variant.pop(key, None)
        if not variant.get("frequency"):
            variant.pop("frequency", None)
        if not variant["shocks"]:
            variant.pop("shocks")
    return result


def pair_keys(protocol):
    """Nadaje klucze partycji wszystkim parom dnia i replikacji.

    Args:
        protocol: Protokół z dniami i liczbą replikacji.

    Returns:
        Lista kluczy pair-YYYY-MM-DD-NNNN w kolejności dni i replikacji od zera.
    """
    return [
        f"pair-{d}-{r:04d}" for d in protocol.days for r in range(protocol.replications)
    ]


def run_experiment(protocol, config: Path, output: Path, *, resume=False) -> Path:
    """Uruchamia lub wznawia eksperyment z atomowym zapisem całych par wariantów.

    Tożsamość obejmuje protokół, wejścia, kod, wersje bibliotek i seedy.
    Ukończone partycje są pomijane; w parze zapisuje się wszystkie warianty razem.

    Args:
        protocol: Zwalidowany protokół eksperymentu.
        config: Ścieżka konfiguracji wejść.
        output: Katalog przebiegu i partycji.
        resume: Czy wznowić istniejący przebieg o zgodnej tożsamości.

    Returns:
        Ścieżka output po wykonaniu wymaganych par.

    Raises:
        ValueError: Niezgodne wejścia, tożsamość wznowienia lub niepoprawny wariant.
    """
    inputs = load_scenario_inputs(protocol, config)
    identity = {
        "protocol": protocol_record(protocol),
        "inputs": inputs.fingerprints,
        "model_origins": inputs.origins,
        "seeds": list(replication_seeds(protocol.base_seed, protocol.replications)),
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name)
            for name in ("numpy", "pandas", "pyarrow", "simpy", "PyYAML")
        },
        "tasks": pair_keys(protocol),
        "crn": "same network/order/seeds; S1 identical noise and boundary draws; S2 adds deterministic local u without resampling; parameter overrides share base draws with existing draw_noise",
    }
    extra_tables = {}
    if inputs.frequency:
        from krakbus.scenarios.frequency_blocks import resource_summary

        for day in protocol.days:
            for v in protocol.variants:
                prepared = inputs.frequency.get((day, v.name))
                plan = (
                    prepared.plan
                    if prepared
                    else inputs.plan.loc[inputs.plan.service_date.eq(day)]
                )
                plan = plan.loc[
                    plan.route_id.astype(str).isin(protocol.routes)
                ].reset_index(drop=True)
                extra_tables[f"plans/{day}/{v.name}.parquet"] = plan
                resources = (
                    prepared.resources
                    if prepared
                    else resource_summary(inputs.networks[day], protocol.routes)
                )
                extra_tables[f"resources/{day}/{v.name}.parquet"] = resources
                if prepared:
                    extra_tables[f"lineage/{day}/{v.name}.parquet"] = prepared.lineage
                    extra_tables[f"audit/{day}/{v.name}.parquet"] = prepared.audit
        identity["frequency_tables"] = {
            name: table_fingerprint(table) for name, table in extra_tables.items()
        }
        identity["crn"] = (
            "S3-v1: original draws mapped by trip_id and stop_sequence; synthetic SHA256 keyed independent streams; unchanged e_d/u; calib boundary keyed by original predecessor"
        )
    sources = {"config.yaml": config}
    expected_sources = {"config.yaml": inputs.fingerprints["config"]}
    if protocol.frozen_model:
        source = protocol.frozen_model
        sources.update(
            {
                "model.yaml": source.model_path,
                "training-origin.json": protocol.snapshot / "snapshot.json",
                "evaluation-origin.json": source.evaluation_snapshot / "snapshot.json",
            }
        )
        expected_sources.update(
            {
                "model.yaml": source.model_sha,
                "training-origin.json": source.training_sha,
                "evaluation-origin.json": source.evaluation_sha,
            }
        )
        for (day, kind), table in inputs.operational_targets.items():
            extra_tables[f"targets/{day}-{kind}.parquet"] = table
        for day, net in inputs.networks.items():
            for name, table in [
                ("trips", net.trips.reset_index()),
                ("stop_times", net.stop_times),
                ("segments", net.segments.reset_index()),
            ]:
                extra_tables[f"networks/{day}/{name}.parquet"] = table
        extra_tables["regions.parquet"] = pd.concat(
            [
                table
                for (day, kind), table in inputs.operational_targets.items()
                if kind == "regions"
            ],
            ignore_index=True,
        )
        identity["operational_tables"] = {
            name: table_fingerprint(table) for name, table in extra_tables.items()
        }
        identity["crn"] = (
            "S4/S5-v1: fixed noise/boundary per pair; masked eta scaling; event order time/departure/arrival/ready/trip/sequence"
        )
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        write_partition(
            output,
            "inputs",
            {
                "plan.parquet": inputs.plan,
                "boundary.parquet": inputs.boundary.table,
                "stops.parquet": inputs.source.stops,
                **extra_tables,
            },
            sources=sources,
            expected_sources=expected_sources,
        )
    for day in protocol.days:
        diagnostics = pd.concat(
            [
                apply_variant(
                    inputs.frequency[day, v.name].network
                    if v.frequency
                    else inputs.networks[day],
                    inputs.cfg,
                    v,
                    protocol.routes,
                )[2]
                for v in protocol.variants
            ],
            ignore_index=True,
        )
        exposures = []
        for v in protocol.variants:
            if v.shocks:
                exposed = shock_exposure(inputs.networks[day], v.shocks)
                exposures.append(
                    exposed.loc[
                        exposed.route_id.astype(str).isin(protocol.routes)
                    ].assign(variant=v.name, service_date=day)
                )
        for replication in range(protocol.replications):
            key = f"pair-{day}-{replication:04d}"
            if completed_partition(output, key):
                continue
            pair = simulate_pair_artifacts(inputs, protocol, day, replication)
            frames = pair.events
            tables = {
                "events.parquet": pd.concat(frames.values(), ignore_index=True),
                "reserve.parquet": diagnostics,
            }
            if protocol.engine == "operational":
                tables["holding.parquet"] = pair.decisions
                tables["chronology.parquet"] = pair.diagnostics
            if exposures:
                tables["exposure.parquet"] = pd.concat(exposures, ignore_index=True)
            write_partition(output, key, tables)
            logger.info("ukończono %s (%s wariantów)", key, len(frames))
    return output


def read_events(output: Path) -> pd.DataFrame:
    """Wczytuje zdarzenia wszystkich ukończonych par przebiegu.

    Args:
        output: Katalog przebiegu z run.json i partycjami.

    Returns:
        Połączona ramka zdarzeń wszystkich dni, replikacji i wariantów.

    Raises:
        ValueError: Partycja jest niekompletna lub nie zawiera wymaganego zestawu
            wariantów.
    """
    identity = json.loads((output / "run.json").read_text())["identity"]
    frames = []
    variants = {v["name"] for v in identity["protocol"]["variants"]}
    for key in identity["tasks"]:
        if not completed_partition(output, key):
            raise ValueError(f"niekompletna para: {key}")
        table = pd.read_parquet(output / "partitions" / key / "events.parquet")
        if set(table.variant) != variants:
            raise ValueError("niekompletne warianty pary")
        frames.append(table)
    return pd.concat(frames, ignore_index=True)


def read_plan(output: Path) -> pd.DataFrame:
    """Wczytuje plan bazowy po sprawdzeniu snapshotu wejść.

    Args:
        output: Katalog przebiegu z partycją inputs.

    Returns:
        Ramka plan.parquet, obejmująca dni eksperymentu.

    Raises:
        ValueError: Snapshot wejść nie przechodzi weryfikacji.
    """
    verify_snapshot(output / "partitions/inputs")
    return pd.read_parquet(output / "partitions/inputs/plan.parquet")


def table_fingerprint(table: pd.DataFrame) -> str:
    """Identyfikuje schemat, wartości, indeks i kolejność ramki.

    Args:
        table: Ramka danych do identyfikacji w manifeście częstotliwości.

    Returns:
        Szesnastkowy SHA256 schematu oraz skrótów wierszy pandas z indeksem.
    """
    schema = json.dumps([(str(c), str(t)) for c, t in zip(table.columns, table.dtypes)])
    return hashlib.sha256(
        schema.encode()
        + pd.util.hash_pandas_object(table, index=True).to_numpy().tobytes()
    ).hexdigest()


def read_variant_plan(output: Path, day: str, variant: str) -> pd.DataFrame:
    """Wczytuje zweryfikowany plan wariantu albo bazowy plan dnia.

    Args:
        output: Katalog przebiegu.
        day: Data obsługi ISO.
        variant: Nazwa wariantu protokołu.

    Returns:
        Plan wariantu S3 lub kopia planu bazowego ograniczona do day.

    Raises:
        ValueError: Snapshot jest niepoprawny lub eksperyment S3 nie zawiera planu
            wariantu.
    """
    record = verify_snapshot(output / "partitions/inputs")
    name = f"plans/{day}/{variant}.parquet"
    if name in record["files"]:
        return pd.read_parquet(output / "partitions/inputs" / name)
    identity = json.loads((output / "run.json").read_text())["identity"]
    if "frequency_tables" in identity:
        raise ValueError("brak planu wariantu S3")
    plan = read_plan(output)
    return plan.loc[plan.service_date.eq(day)].copy()
