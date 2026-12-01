"""Porównuje dwie reguły wysłania autobusu rezerwowego z Os. Podwawelskiego."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from city_disruptions import SEEDS, load_inputs, prepare_cases
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from krakbus.scenarios.shocks import apply_shocks
from krakbus.sim.chronological import run_chronological
from krakbus.sim.model import trip_l_min
from krakbus.sim.noise import draw_noise

DECISION = 17 * 3600
DEFAULT_REACTION_MIN = 2
END = DECISION + 3600
ORIGIN = "11321"
# Jeden kierunek i docelowy słupek dla każdej porównywanej oferty.
SERVICES = {"124": ("1", "11514"), "300": ("0", "11470"), "708": ("0", "13314")}
POLICIES = ("control", "delay", "gap")


def _services(net, direct):
    trips, st = net.trips, net.stop_times
    first = trips.row_start.to_numpy()
    last = first + trips.n_rows.to_numpy() - 1
    stops = st.stop_id.astype(str).to_numpy()
    affected_routes = set(trips.loc[direct, "route_id"].astype(str))
    services = {}
    for route, (direction, terminal) in SERVICES.items():
        positions = np.flatnonzero(
            trips.route_id.astype(str).eq(route)
            & trips.direction_id.astype(str).eq(direction)
            & (stops[first] == ORIGIN)
            & (stops[last] == terminal)
        )
        if len(positions) < 2 or route not in affected_routes:
            raise ValueError(f"Brak oferty lub ekspozycji linii {route}")
        services[route] = positions
    return services


def _forecast(
    positions, first, last, previous, arrivals, departures, arr, dep, minimum
):
    past = positions[departures[first[positions]] <= DECISION]
    pending = positions[departures[first[positions]] > DECISION]
    if not len(past) or not len(pending):
        raise ValueError("Brak odjazdu przed lub po decyzji")
    estimates = []
    for p in pending:
        a = first[p]
        estimate = max(DECISION, dep[a])
        dwell = dep[a] - arr[a]
        if arrivals[a] <= DECISION:
            estimate = max(estimate, arrivals[a] + dwell)
        q = previous[p]
        if q >= 0:
            b = last[q]
            if arrivals[b] <= DECISION:
                finish = arrivals[b]
            else:
                # Znamy tylko wykonane odjazdy. Pozostałą drogę prognozujemy
                # według czasu planowego, co najmniej do chwili decyzji.
                known = np.flatnonzero(departures[first[q] : b] <= DECISION)
                finish = arr[b]
                if len(known):
                    k = first[q] + known[-1]
                    finish = max(DECISION, departures[k] + arr[b] - dep[k])
            estimate = max(estimate, finish + max(dwell, minimum[p]))
        estimates.append((estimate, dep[a], p))
    estimate, scheduled, p = min(estimates)
    prior = departures[first[past]].max()
    return {
        "previous_s": float(prior),
        "next_s": float(estimate),
        "delay_s": float(estimate - scheduled),
        "gap_s": float(estimate - prior),
        "trip": int(p),
    }


def _mean_wait(departures):
    upcoming = departures[departures > DECISION]
    if not len(upcoming) or upcoming[-1] < END:
        raise ValueError("Brak pełnego pokrycia okna oczekiwania")
    # Całka z czasu do następnego odjazdu. Dla każdego odcinka
    # przed odjazdem jest to pole trapezu, także przy uciętym oknie.
    cut = np.searchsorted(upcoming, END, side="left") + 1
    upcoming = upcoming[:cut]
    starts = np.r_[DECISION, upcoming[:-1]]
    stops = np.minimum(upcoming, END)
    area = (stops - starts) * (upcoming - (starts + stops) / 2)
    return float(area.sum() / (END - DECISION))


def _measure(departures, selected_route, launch):
    gaps, waits = [], []
    useful = False
    for route, regular in departures.items():
        at = np.searchsorted(regular, DECISION, side="right")
        if not 0 < at < len(regular):
            raise ValueError("Brak pary odjazdów obejmującej chwilę decyzji")
        left, right = regular[at - 1 : at + 1]
        gap = right - left
        offered = regular
        if route == selected_route:
            offered = np.sort(np.r_[regular, launch])
            useful = left < launch < right
            if useful:
                gap = max(launch - left, right - launch)
        gaps.append(gap)
        waits.append(_mean_wait(offered))
    return {
        "worst_gap_s": float(max(gaps)),
        "mean_wait_s": float(np.mean(waits)),
        "split_actual_gap": useful,
    }


def _choose(snapshot, launch):
    allowed = [
        route
        for route, pred in snapshot.items()
        if pred["previous_s"] <= launch - 60 and pred["next_s"] >= launch + 60
    ]
    choices = {"control": None}
    for policy, metric in (("delay", "delay_s"), ("gap", "gap_s")):
        choices[policy] = min(
            allowed,
            key=lambda route: (-snapshot[route][metric], int(route)),
            default=None,
        )
    return choices


def _run(net, model, location, launches):
    loc, shock, direct, _, _ = next(prepare_cases(net, [location]))
    if loc["id"] != "P1":
        raise ValueError("Nieprawidłowa lokalizacja zakłócenia")
    trips, st = net.trips, net.stop_times
    first = trips.row_start.to_numpy()
    last = first + trips.n_rows.to_numpy() - 1
    previous = trips.index.get_indexer(trips.prev_trip)
    minimum = trip_l_min(net, model)
    arr, dep = st.arr_s.to_numpy(), st.dep_s.to_numpy()
    services = _services(net, direct)
    all_trips = np.arange(len(trips))
    values = {launch: [] for launch in launches}
    forecasts, examples = [], {}
    for seed in SEEDS:
        noise = draw_noise(net, model, seed)
        shock_noise = apply_shocks(noise, net, model, (shock,))
        delay = run_chronological(net, all_trips, shock_noise, model, {})
        arrivals, departures = arr + delay, dep + delay
        if not np.isfinite(departures).all():
            raise ValueError("Brak symulowanego czasu odjazdu")
        snapshot = {
            route: _forecast(
                positions,
                first,
                last,
                previous,
                arrivals,
                departures,
                arr,
                dep,
                minimum,
            )
            for route, positions in services.items()
        }
        actual = {
            route: np.sort(departures[first[positions]])
            for route, positions in services.items()
        }
        for route, pred in snapshot.items():
            forecasts.append(
                {
                    "seed": seed,
                    "route": route,
                    **pred,
                    "trip": trips.index[pred["trip"]],
                }
            )
        for launch in launches:
            choices = _choose(snapshot, launch)
            for policy, route in choices.items():
                p = snapshot[route]["trip"] if route is not None else None
                values[launch].append(
                    {
                        "seed": seed,
                        "policy": policy,
                        "route": route,
                        "reserve_trip": trips.index[p] if p is not None else None,
                        "reserve_s": float(arr[last[p]] - dep[first[p]])
                        if p is not None
                        else 0,
                        **_measure(actual, route, launch),
                    }
                )
            if launch not in examples and choices["delay"] != choices["gap"]:
                examples[launch] = {
                    "seed": seed,
                    "choices": choices,
                    "forecast": snapshot,
                    "departures_s": {
                        route: times[
                            (times >= DECISION - 1800) & (times <= DECISION + 1800)
                        ].tolist()
                        for route, times in actual.items()
                    },
                }
    return values, pd.DataFrame(forecasts), examples


def _summary(values):
    rng = np.random.default_rng(119)
    indices = rng.integers(len(SEEDS), size=(5000, len(SEEDS)))
    summary = {}
    for name in ("worst_gap_s", "mean_wait_s"):
        data = values.pivot(index="seed", columns="policy", values=name)
        summary[name] = {"means": data.mean().to_dict(), "paired_delta": {}}
        for policy, reference in (
            ("delay", "control"),
            ("gap", "control"),
            ("gap", "delay"),
        ):
            diff = (data[policy] - data[reference]).to_numpy()
            summary[name]["paired_delta"][f"{policy}-{reference}"] = {
                "mean": float(diff.mean()),
                "ci95": np.quantile(
                    diff[indices].mean(axis=1), [0.025, 0.975]
                ).tolist(),
            }
    choices = values.pivot(index="seed", columns="policy", values="route").fillna("")
    summary["different_decisions"] = int(choices.delay.ne(choices.gap).sum())
    for policy in POLICIES[1:]:
        rows = values.loc[values.policy.eq(policy)]
        summary[policy] = {
            "dispatches": int(rows.route.notna().sum()),
            "actual_gap_splits": int(rows.split_actual_gap.sum()),
            "mean_reserve_s_per_dispatch": float(
                rows.loc[rows.route.notna(), "reserve_s"].mean()
            )
            if rows.route.notna().any()
            else None,
            "routes": rows.route.value_counts().to_dict(),
        }
    return summary


def _plot_example(example, launch, path):
    fig = Figure(figsize=(8.4, 3.4), layout="constrained")
    ax = fig.subplots()
    labels = {
        "delay": "Rezerwa: największe opóźnienie",
        "gap": "Rezerwa: najdłuższa przerwa",
    }
    colors = {"delay": "#c15a28", "gap": "#137c79"}
    for y, (route, departures) in enumerate(example["departures_s"].items()):
        times = (np.asarray(departures) - DECISION) / 60
        before, after = times[times <= 0], times[times > 0]
        ax.hlines(y, before[-1], after[0], color="#c8d5e2", linewidth=5, zorder=1)
        ax.scatter(times, np.full(len(times), y), color="#263b54", s=33, zorder=2)
        for policy, color in colors.items():
            if example["choices"][policy] == route:
                ax.scatter(
                    (launch - DECISION) / 60, y, marker="D", color=color, s=64, zorder=3
                )
    ax.axvline(0, color="#748394", linestyle="--", linewidth=1)
    ax.set(
        xlim=(-10, 15),
        ylim=(-0.6, 2.6),
        xticks=[-10, -5, 0, 2, 5, 10, 15],
        xticklabels=["16:50", "16:55", "17:00", "17:02", "17:05", "17:10", "17:15"],
        yticks=range(len(SERVICES)),
        yticklabels=list(SERVICES),
        xlabel="Godzina odjazdu z Os. Podwawelskiego",
        ylabel="Linia",
        title="Dwie decyzje o wysłaniu tego samego autobusu rezerwowego",
    )
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)
    handles = [
        Line2D(
            [], [], marker="o", linestyle="", color="#263b54", label="Zwykły odjazd"
        ),
        *[
            Line2D([], [], marker="D", linestyle="", color=color, label=labels[policy])
            for policy, color in colors.items()
        ],
    ]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.23),
        ncols=3,
        frameon=False,
        fontsize=8.5,
    )
    fig.savefig(path, dpi=180)


def main():
    """Uruchamia pilotaż z lokalnych artefaktów scenariusza miejskiego."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path("data/processed/m6-20261107-v1")
    )
    parser.add_argument("--static", type=Path, default=Path("data/raw_A/static"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--protocol",
        type=Path,
        default=Path("configs/experiments/city-20261107/disruptions.json"),
    )
    parser.add_argument(
        "--reaction-minutes", type=int, nargs="+", default=[DEFAULT_REACTION_MIN]
    )
    args = parser.parse_args()
    minutes = args.reaction_minutes
    if len(set(minutes)) != len(minutes) or any(
        not 0 < value < 60 for value in minutes
    ):
        parser.error("Czasy reakcji muszą być różnymi liczbami od 1 do 59 minut.")
    protocol = json.loads(args.protocol.read_text())
    net, model, _, _, hashes = load_inputs(args.root, args.static)
    if (
        hashes != protocol["inputs_sha256"]
        or net.service_date != protocol["service_date"]
    ):
        raise ValueError("Wejścia różnią się od protokołu miejskiego")
    location = next(loc for loc in protocol["locations"] if loc["id"] == "P1")
    launches = [DECISION + 60 * value for value in minutes]
    results, forecasts, examples = _run(net, model, location, launches)
    args.out.mkdir(parents=True, exist_ok=False)
    for reaction, launch in zip(minutes, launches, strict=True):
        output = args.out
        if len(minutes) > 1:
            output /= f"reaction-{reaction}m"
            output.mkdir()
        values = pd.DataFrame(results[launch])
        example = examples.get(launch)
        values.to_csv(output / "pairs.csv", index=False)
        forecasts.to_csv(output / "forecasts.csv", index=False)
        result = {
            "day": net.service_date,
            "seeds": list(SEEDS),
            "inputs": hashes,
            "metrics": _summary(values),
            "example": example,
        }
        if reaction != DEFAULT_REACTION_MIN:
            result["reaction_minutes"] = reaction
        (output / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
        if example is not None:
            _plot_example(example, launch, output / "example.png")


if __name__ == "__main__":
    main()
