"""Nowa ocena zapisanych prognoz po poprawce metryk; bez ponownego DES."""

import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition, open_run, write_partition
from krakbus.validation.inputs import load_inputs
from krakbus.validation.loops import loop_pairs
from krakbus.validation.metrics import score
from krakbus.validation.protocol import Protocol
from krakbus.validation.uncertainty import summarize_days


def rescore(source: Path, output: Path, snapshot: Path, registry: Path):
    """Przelicza metryki istniejących predykcji na odświeżonym wsparciu obserwacji.

    Args:
        source: Katalog źródłowej, niezmiennej migawki.
        output: Docelowy katalog artefaktu lub plik wynikowy.
        snapshot: Katalog migawki wejść z manifestem `snapshot.json`.
        registry: Katalog rejestru zamrożonych modeli.

    Returns:
        Katalog wynikowy zawierający zweryfikowane partycje nowych ocen.
    """
    record = json.loads((source / "run.json").read_text())
    protocol = Protocol(**record["identity"]["protocol"])
    inputs = load_inputs(snapshot, registry, protocol)
    previous = record["identity"]["inputs"]
    if previous["snapshot"] != inputs.fingerprints["snapshot"] or any(
        inputs.fingerprints["model"].get(name) != value
        for name, value in previous["model"].items()
    ):
        raise ValueError("rescore wymaga tych samych danych i modeli")
    if previous.get("gtfs") != inputs.fingerprints.get("gtfs"):
        raise ValueError("rescore wymaga tego samego GTFS")
    code = {
        str(path.relative_to(ROOT)): sha256(path)
        for path in (ROOT / "src/krakbus/validation").glob("*.py")
    }
    open_run(
        output,
        {
            "protocol": asdict(protocol),
            "inputs": inputs.fingerprints,
            "source_run_sha256": sha256(source / "run.json"),
            "scoring_code": code,
        },
        resume=False,
    )

    def copy_partition(key, overrides=None):
        original = source / "partitions" / key
        verified = verify_snapshot(original)
        tables = overrides or {}
        sources = {
            name: original / name for name in verified["files"] if name not in tables
        }
        sources[f"parent/{key}-snapshot.json"] = original / "snapshot.json"
        if key == "audit":
            sources.update({"scoring-code/" + name: ROOT / name for name in code})
            sources["parent/run.json"] = source / "run.json"
        return write_partition(output, key, tables, sources=sources)

    copy_partition(
        "audit",
        {
            "plan.parquet": inputs.plan,
            "observed.parquet": inputs.observed,
            "stops.parquet": inputs.stops,
            "coverage.parquet": inputs.statuses,
            "training.parquet": inputs.training,
            "day-starts.parquet": pd.DataFrame(
                [
                    {"service_date": day, "day_start": net.day_start}
                    for day, net in inputs.networks.items()
                ]
            ),
            **{
                f"network/{day}/{name}.parquet": table
                for day, net in inputs.networks.items()
                for name, table in {
                    "trips": net.trips.reset_index(),
                    "stop_times": net.stop_times,
                    "segments": net.segments.reset_index(),
                }.items()
            },
        },
    )
    if completed_partition(source, "predict"):
        copy_partition("predict")
        predictions = pd.read_parquet(output / "partitions/predict/events.parquet")
        for conditional, name in ((False, "compare"), (True, "conditional")):
            variants = tuple(
                v for v in protocol.variants if (v == "m3_known_day") == conditional
            )
            if not variants:
                continue
            local = replace(protocol, variants=variants)
            tables = score(
                inputs.plan,
                inputs.observed,
                predictions.loc[predictions.variant.isin(variants)],
                local,
            )
            tables["summary"] = summarize_days(tables["metrics"], local)
            write_partition(
                output,
                name,
                {
                    key + ".parquet": frame.assign(conditional=True)
                    if conditional
                    else frame
                    for key, frame in tables.items()
                },
            )
    elif completed_partition(source, "blocks"):
        copy_partition("block-graph")
        reference = loop_pairs(inputs.plan, inputs.observed, require_same_vehicle=True)
        loops = pd.read_parquet(source / "partitions/blocks/loops.parquet")
        loops = loops.merge(reference[KEY], on=KEY, validate="many_to_one")
        copy_partition("blocks", {"loops.parquet": loops})
    else:
        raise ValueError("brak zapisanych prognoz albo ukończonego city")
    return output


def main():
    """Uruchamia interfejs wiersza poleceń modułu i zapisuje lub loguje wyniki."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "output", "snapshot", "registry"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    rescore(args.source, args.output, args.snapshot, args.registry)


if __name__ == "__main__":
    main()
