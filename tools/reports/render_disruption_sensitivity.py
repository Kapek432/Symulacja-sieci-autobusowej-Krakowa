"""Zestawia wyniki zakłóceń dla trzech dób i rysuje krzywe odpowiedzi."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.validation.artifacts import completed_partition

METRICS = ("downstream_trips", "last_impact_after_end_s")


def _read(protocol, digest, output):
    frames = []
    for day, inputs in protocol["days"].items():
        run = output / day
        record = json.loads((run / "run.json").read_text())
        if record["identity"] != {"day": day, "protocol_sha256": digest}:
            raise ValueError(f"Niezgodna tożsamość przebiegu {day}")
        expected = pd.MultiIndex.from_product(
            [[loc["id"] for loc in inputs["locations"]], protocol["doses_s"]],
            names=["id", "dose_s"],
        )
        for seed in protocol["seeds"]:
            key = f"day-{day}-s{seed}"
            if not completed_partition(run, key):
                raise ValueError(f"Brak ukończonej replikacji {key}")
            frame = pd.read_parquet(run / "partitions" / key / "pairs.parquet")
            actual = pd.MultiIndex.from_frame(frame[["id", "dose_s"]])
            if (
                not actual.is_unique
                or set(actual) != set(expected)
                or not frame.day.eq(day).all()
                or not frame.seed.eq(seed).all()
            ):
                raise ValueError(f"Niespójne wyniki replikacji {key}")
            frames.append(frame)
    result = pd.concat(frames, ignore_index=True)
    for metric in METRICS:
        by_dose = result.pivot(
            index=["day", "id", "seed"], columns="dose_s", values=metric
        )
        if (np.diff(by_dose.to_numpy(), axis=1) < -1e-6).any():
            raise ValueError(f"Malejący skutek większego zakłócenia: {metric}")
    return result


def _aggregate(pairs, protocol):
    seeds = protocol["seeds"]
    boot = protocol["bootstrap"]
    sample = np.random.default_rng(boot["seed"]).integers(
        0, len(seeds), size=(boot["resamples"], len(seeds))
    )
    rows = []
    for (day, dose, location), values in pairs.groupby(["day", "dose_s", "id"]):
        values = values.set_index("seed").loc[seeds]
        row = {"day": day, "dose_s": dose, "id": location}
        for ranking in ("frequency", "reserve"):
            if values[ranking].nunique() != 1:
                raise ValueError("Ranking z rozkładu zależy od ziarna")
            row[ranking] = int(values[ranking].iloc[0])
        row["runs_with_affected_block_end"] = int(
            values.affected_block_ends.gt(0).sum()
        )
        for metric in METRICS:
            series = values[metric].to_numpy(float)
            low, high = np.quantile(series[sample].mean(axis=1), [0.025, 0.975])
            row[metric] = float(series.mean())
            row[f"{metric}_low"] = float(low)
            row[f"{metric}_high"] = float(high)
        rows.append(row)
    cases = pd.DataFrame(rows)
    rankings = []
    for (day, dose), group in cases.groupby(["day", "dose_s"]):
        rank = group[["frequency", "reserve", "downstream_trips"]].rank()
        rho = rank.corr()["downstream_trips"]
        rankings.append(
            {
                "day": day,
                "dose_s": dose,
                "frequency_rho": float(rho.frequency)
                if pd.notna(rho.frequency)
                else None,
                "reserve_rho": float(rho.reserve) if pd.notna(rho.reserve) else None,
            }
        )
    return cases, rankings


def _plot(cases, protocol, output):
    days = list(protocol["days"])
    labels = {
        loc["id"]: f"{loc['from_name']} → {loc['to_name']}"
        for loc in protocol["days"][days[0]]["locations"]
    }
    fig, axes = plt.subplots(
        2, len(days), sharex=True, sharey="row", figsize=(11, 6.5), layout="constrained"
    )
    for col, day in enumerate(days):
        axes[0, col].set_title(pd.Timestamp(day).strftime("%d.%m.%Y"))
        for row, (metric, divisor) in enumerate(zip(METRICS, (1, 60), strict=True)):
            ax = axes[row, col]
            for idx, (location, group) in enumerate(
                cases[cases.day.eq(day)].groupby("id")
            ):
                x = group.dose_s / 60
                color = f"C{idx}"
                ax.plot(
                    x,
                    group[metric] / divisor,
                    "o-",
                    color=color,
                    label=labels[location],
                )
                ax.fill_between(
                    x,
                    group[f"{metric}_low"] / divisor,
                    group[f"{metric}_high"] / divisor,
                    color=color,
                    alpha=0.13,
                )
            ax.set(xticks=[2, 5, 10], ylim=(0, None))
            ax.grid(alpha=0.25)
    axes[0, 0].set_ylabel("Pośrednio opóźnione kursy")
    axes[1, 0].set_ylabel("Ostatni skutek po 17:00 [min]")
    fig.supxlabel("Dodatkowy czas jazdy [min]")
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, names, loc="outside upper center", ncols=2, fontsize=9)
    fig.savefig(output, dpi=170)
    plt.close(fig)


def main():
    """Sprawdza wszystkie replikacje i zapisuje agregaty oraz wykres."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("protocol", "results", "summary", "figure"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text())
    digest = sha256(args.protocol)
    pairs = _read(protocol, digest, args.results)
    cases, rankings = _aggregate(pairs, protocol)
    args.figure.parent.mkdir(parents=True, exist_ok=True)
    _plot(cases, protocol, args.figure)
    summary = {
        "protocol_sha256": digest,
        "cases": cases.to_dict("records"),
        "rankings": rankings,
    }
    args.summary.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(pd.DataFrame(rankings).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
