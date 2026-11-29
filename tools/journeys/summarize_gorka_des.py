"""Zestawia sparowane czasy podróży, przesiadki i kontrole przebiegów Górki Narodowej."""

import argparse
import json
from pathlib import Path

import pandas as pd

from krakbus.observed.manifest import atomic_write_bytes
from krakbus.validation.artifacts import completed_partition

JOURNEY_KEYS = ["date", "seed", "origin", "destination", "start_min"]
TRANSFER_KEYS = ["date", "seed", "direction", "incoming", "incoming_visit"]
WEEKEND = ("2026-11-14", "2026-11-15")


def _read_results(output):
    identity = json.loads((output / "run.json").read_text())["identity"]
    if identity["kind"] != "gorka-narodowa-des-v1":
        raise ValueError("Inny eksperyment niż pilotaż DES Górki Narodowej")
    partitions = []
    for day in identity["dates"]:
        for seed in identity["seeds"]:
            key = f"{day}-s{seed}"
            if not completed_partition(output, key):
                raise ValueError(f"Brak kompletnej partycji {key}")
            partitions.append(output / "partitions" / key)
    return {
        table: pd.concat(
            [
                pd.read_parquet(partition / f"{table}.parquet")
                for partition in partitions
            ],
            ignore_index=True,
        )
        for table in ("journeys", "barei", "audit")
    }


def _journeys(frame):
    baseline = (
        frame[frame.variant.eq("bazowy")].set_index(JOURNEY_KEYS).realized_total_s
    )
    if not baseline.index.is_unique:
        raise ValueError("Próby bazowe występują więcej niż raz")
    rows = []
    for (variant, donor), variant_rows in frame.groupby(["variant", "donor"]):
        sample = variant_rows.set_index(JOURNEY_KEYS)
        if not sample.index.is_unique or set(sample.index) != set(baseline.index):
            raise ValueError(f"Inna siatka podróży w {variant}/{donor}")
        sample = sample.assign(
            change_s=sample.realized_total_s - baseline
        ).reset_index()
        subsets = {
            "wszystkie_proby": sample,
            "weekend_19_22": sample[
                sample.date.isin(WEEKEND) & sample.start_min.ge(19 * 60)
            ],
        }
        for period, scoped in subsets.items():
            for (origin, dest), relation in scoped.groupby(["origin", "destination"]):
                real = relation.realized_total_s / 60
                changes = relation.change_s.dropna()
                rows.append(
                    {
                        "period": period,
                        "origin": origin,
                        "destination": dest,
                        "variant": variant,
                        "donor": donor,
                        "trials": len(relation),
                        "paired_trips": changes.size,
                        "no_connection": real.isna().sum(),
                        "plan_median_min": relation.planned_total_s.median() / 60,
                        "median_min": real.median(),
                        "p90_min": real.quantile(0.90),
                        "paired_mean_change_min": changes.mean() / 60,
                        "faster_at_least_minute": changes.le(-60).sum(),
                        "slower_at_least_minute": changes.ge(60).sum(),
                        "direct": relation.realized_transfers.eq(0).sum(),
                        "uses_added": relation.uses_added.sum(),
                    }
                )
    return pd.DataFrame(rows)


def _transfers(frame):
    reference = frame[frame.variant.eq("bazowy")].set_index(TRANSFER_KEYS)
    revised = frame[frame.variant.eq("zgrana_128")].set_index(TRANSFER_KEYS)
    if not (
        reference.index.is_unique
        and revised.index.is_unique
        and set(reference.index) == set(revised.index)
    ):
        raise ValueError("Nie można sparować tych samych przyjazdów przed przesiadką")
    results = []
    for variant, entries in (("bazowy", reference), ("zgrana_128", revised)):
        for direction, rows in entries.groupby(level="direction"):
            paired = reference.loc[rows.index]
            results.append(
                {
                    "variant": variant,
                    "direction": direction,
                    "unique_arrivals": len(
                        rows.reset_index().drop_duplicates(
                            [key for key in TRANSFER_KEYS if key != "seed"]
                        )
                    ),
                    "trials": len(rows),
                    "caught": rows.caught.sum(),
                    "lost": (~rows.caught).sum(),
                    "no_next_departure": rows.next_gap_s.isna().sum(),
                    "planned_gap_mean_min": rows.planned_gap_s.mean() / 60,
                    "realized_gap_mean_min": rows.next_gap_s.mean() / 60,
                    "realized_gap_p90_min": rows.next_gap_s.quantile(0.9) / 60,
                    "paired_realized_gap_change_min": (
                        rows.next_gap_s - paired.next_gap_s
                    ).mean()
                    / 60,
                }
            )
    return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", type=Path, help="Katalog uruchomienia compare_gorka_des"
    )
    args = parser.parse_args()
    tables = _read_results(args.output)
    for name, frame in (
        ("summary-journeys", _journeys(tables["journeys"])),
        ("summary-barei", _transfers(tables["barei"])),
        (
            "summary-audit",
            tables["audit"].sort_values(["date", "seed", "variant", "donor"]),
        ),
    ):
        atomic_write_bytes(
            args.output / f"{name}.csv", frame.to_csv(index=False).encode()
        )


if __name__ == "__main__":
    main()
