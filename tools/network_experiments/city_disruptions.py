"""Porównuje miejscowe zakłócenia w tej samej dobie miejskiej DES."""

import argparse
import json
import shutil
import tempfile
from dataclasses import asdict, replace
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.shock_metrics import descendants
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import base_increments
from krakbus.sim.network import build_network, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.viz.des_replay import build_positions, write_replay

matplotlib.use("Agg")
from matplotlib import pyplot as plt

TZ = "Europe/Warsaw"
START, END = 16 * 3600 + 1800, 17 * 3600
DOSE_S, THRESHOLD_S = 300, 60
SEEDS = tuple(range(30))
LOCATIONS = 6
MIN_SEPARATION_M = 750
TOL = 1e-6


def load_inputs(root, static):
    replay = root / "replay-v1"
    meta = json.loads((replay / "city-m6-replay.meta.json").read_text())
    run = json.loads((replay / "run.json").read_text())
    registry = root / "scaleout-remaining-v1/registry"
    verify_snapshot(registry)
    gtfs = static / Path(meta["gtfs"]).name
    network_file = replay / "network.json"
    sources = {
        "gtfs": (gtfs, run["gtfs_sha256"]),
        "network": (network_file, meta["network_sha256"]),
        "preview_events": (replay / "preview-events.parquet", meta["events_sha256"]),
        "registry": (registry / "snapshot.json", meta["registry_sha256"]),
    }
    hashes = {key: sha256(path) for key, (path, _) in sources.items()}
    if hashes != {key: expected for key, (_, expected) in sources.items()}:
        raise ValueError("Niezgodne źródła względem replayu M6.")
    # Jedna zamrożona wersja wystarcza dla tej doby. Poniżej sprawdzamy ją
    # względem kompletnego planu pierwotnego eksportu, łącznie z sekundami.
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / gtfs.name).symlink_to(gtfs.resolve())
        net = build_network(
            index_schedule(load_schedule(Path(tmp))), meta["service_date"], TZ
        )
    oracle = pd.read_parquet(sources["preview_events"][0])
    cols = ["trip_id", "stop_sequence", "stop_id", "arr_s", "dep_s"]
    pd.testing.assert_frame_equal(
        net.stop_times[cols].reset_index(drop=True), oracle[cols], check_dtype=False
    )
    cfg, _ = ModelRegistry.load(registry).resolve(
        sorted(net.trips.route_id.astype(str).unique())
    )
    model = replace(cfg.model, min_travel_s=1.0)
    network = json.loads(network_file.read_text())
    return net, model, network, oracle, hashes


def choose_locations(net, network):
    """Wybiera ruchliwe skierowane odcinki z rozkładu, przed odczytem efektów."""
    st = net.stop_times
    rows = st.loc[
        st.seg_id.ge(0) & st.dep_s.ge(START) & st.dep_s.lt(END), ["seg_id", "trip_id"]
    ]
    rows = rows.join(net.trips.route_id, on="trip_id")
    counts = rows.groupby("seg_id").agg(
        passages=("trip_id", "size"), routes=("route_id", "nunique")
    )
    stops = {s["stop_id"]: s for s in network["stops"]}
    geometry = {(s["from_stop"], s["to_stop"]): s for s in network["segments"]}
    candidates = counts.loc[counts.routes.ge(2)].join(
        net.segments[["from_stop", "to_stop"]]
    )
    candidates = candidates.sort_values(
        ["passages", "routes", "from_stop", "to_stop"],
        ascending=[False, False, True, True],
    )
    chosen = []
    for row in candidates.itertuples():
        a, b = str(row.from_stop), str(row.to_stop)
        if (a, b) not in geometry or a not in stops or b not in stops:
            continue
        x, z = ((stops[a][axis] + stops[b][axis]) / 2 for axis in ("x", "z"))
        if any(np.hypot(x - s["x"], z - s["z"]) < MIN_SEPARATION_M for s in chosen):
            continue
        chosen.append(
            {
                "id": f"P{len(chosen) + 1}",
                "from_stop": a,
                "to_stop": b,
                "from_name": stops[a]["name"],
                "to_name": stops[b]["name"],
                "passages": row.passages,
                "routes": row.routes,
                "x": x,
                "z": z,
            }
        )
        if len(chosen) == LOCATIONS:
            return chosen
    raise ValueError("Nie znaleziono sześciu odpowiednio rozdzielonych odcinków.")


def prepare_cases(net, locations):
    """Wyznacza bezpośrednią ekspozycję i osiągalność przez obiegi z samego planu."""
    for loc in locations:
        shock = SegmentShock(loc["from_stop"], loc["to_stop"], START, END, DOSE_S)
        exp = shock_exposure(net, (shock,))
        if len(exp) != loc["passages"]:
            raise ValueError(f"Niezgodna ekspozycja w {loc['id']}.")
        direct = exp.trip_id.unique()
        all_reached = descendants(net.trips, direct)
        keys = ["trip_id", "stop_sequence"]
        hit = pd.MultiIndex.from_frame(net.stop_times[keys]).isin(
            pd.MultiIndex.from_frame(exp[keys])
        )
        yield loc, shock, direct, all_reached, hit


def measure(net, arr, base, changed, direct, reached):
    """Zlicza kursy według maksymalnego skutku i sumuje przyrosty na ich końcach."""
    effect = changed - base
    st = net.stop_times
    np.testing.assert_allclose(effect[~st.trip_id.isin(reached)], 0, atol=TOL, rtol=0)
    if (effect < -TOL).any() or not np.isfinite(effect).all():
        raise ValueError("Ujemny lub nieokreślony efekt dodatniego zakłócenia.")
    trip_at = np.repeat(np.arange(len(net.trips)), net.trips.n_rows.to_numpy(int))
    peak = np.zeros(len(net.trips))
    np.maximum.at(peak, trip_at, effect)
    exposed = net.trips.index.isin(direct)
    hit = peak >= THRESHOLD_S - TOL
    affected_events = effect >= THRESHOLD_S - TOL
    end = net.trips.row_start.to_numpy(int) + net.trips.n_rows.to_numpy(int) - 1
    last_in_block = ~net.trips.index.isin(net.trips.prev_trip.dropna())
    # Ostatni istotny przyjazd ma czas z wariantu zakłócenia. Jeżeli ostatni
    # przyjazd bloku nadal jest dotknięty, nie znamy dalszego losu zakłócenia.
    after = max(
        0.0,
        float((arr[affected_events] + changed[affected_events]).max(initial=END) - END),
    )
    return {
        "direct_trips": int((hit & exposed).sum()),
        "downstream_trips": int((hit & ~exposed).sum()),
        "affected_routes": int(net.trips.route_id[hit].nunique()),
        "downstream_routes": int(net.trips.route_id[hit & ~exposed].nunique()),
        "terminal_extra_s": float(np.maximum(effect[end], 0).sum()),
        "last_impact_after_end_s": after,
        "affected_block_ends": int((affected_events[end] & last_in_block).sum()),
        "impact_after_midnight": bool(
            ((arr + changed >= 86400) & affected_events).any()
        ),
    }


def run_pairs(net, model, oracle, cases):
    selected = select_trips(net, None)
    arr = net.stop_times.arr_s.to_numpy(float)
    results, demo_delays = [], {}
    for seed in SEEDS:
        noise = draw_noise(net, model, seed)
        starts = chronological_boundary(net, selected, noise, model, None)
        base = run_chronological(net, selected, noise, model, starts)
        if seed == 0:
            np.testing.assert_allclose(base, oracle.arr_delay_s, atol=TOL, rtol=0)
        inc = base_increments(net, noise, model)
        for loc, shock, direct, reached, exposure in cases:
            shifted = apply_shocks(noise, net, model, (shock,))
            np.testing.assert_allclose(
                base_increments(net, shifted, model) - inc,
                DOSE_S * exposure,
                atol=TOL,
                rtol=0,
            )
            changed = run_chronological(net, selected, shifted, model, starts)
            results.append(
                {
                    "id": loc["id"],
                    "seed": seed,
                    **measure(net, arr, base, changed, direct, reached),
                }
            )
            if seed == 0:
                demo_delays[loc["id"]] = changed
        if seed == 0:
            demo_delays["baseline"] = base
        if (seed + 1) % 5 == 0:
            print(f"Ziarna: {seed + 1}/{len(SEEDS)}", flush=True)
    return pd.DataFrame(results), demo_delays


def summarize(pairs, locations):
    """Bootstrapuje całe sparowane ziarna, wspólne dla wszystkich lokalizacji."""
    samples = np.random.default_rng(87).integers(0, len(SEEDS), size=(5000, len(SEEDS)))
    ranking = []
    for loc in locations:
        group = pairs.loc[pairs.id.eq(loc["id"])].set_index("seed").loc[list(SEEDS)]
        metrics = {}
        for name in group.columns.drop("id"):
            series = group[name].to_numpy(float)
            boot = series[samples].mean(axis=1)
            metrics[name] = [
                float(series.mean()),
                *np.quantile(boot, [0.025, 0.975]).tolist(),
            ]
        ranking.append({**loc, "metrics": metrics})
    return sorted(
        ranking, key=lambda row: (-row["metrics"]["downstream_trips"][0], row["id"])
    )


def figures(ranking, network, output):
    fig, (ax, bars) = plt.subplots(1, 2, figsize=(12, 6), layout="constrained")
    for seg in network["segments"]:
        x, z = np.asarray(seg["points"]).reshape(-1, 2).T / 1000
        ax.plot(x, z, color="#bfc8cf", lw=0.4, zorder=1)
    for i, loc in enumerate(ranking, 1):
        x, z = loc["x"] / 1000, loc["z"] / 1000
        ax.scatter(x, z, s=240, color="#005d83", edgecolor="white", zorder=2)
        ax.text(
            x,
            z,
            str(i),
            ha="center",
            va="center",
            color="white",
            weight="bold",
            zorder=3,
        )
    ax.set(
        aspect="equal",
        xlabel="Wschód [km]",
        ylabel="Północ [km]",
        title="Testowane lokalizacje",
    )
    # Wyświetlamy obszar badanych punktów, aby w centrum nie nakładały się numery.
    ax.set_xlim(
        min(r["x"] for r in ranking) / 1000 - 1.2,
        max(r["x"] for r in ranking) / 1000 + 1.2,
    )
    ax.set_ylim(
        min(r["z"] for r in ranking) / 1000 - 1.2,
        max(r["z"] for r in ranking) / 1000 + 1.2,
    )
    means, lower, upper = np.array(
        [r["metrics"]["downstream_trips"] for r in ranking]
    ).T
    labels = [
        f"{i}. {r['from_name']} → {r['to_name']}" for i, r in enumerate(ranking, 1)
    ]
    bars.barh(
        labels, means, xerr=[means - lower, upper - means], color="#005d83", capsize=3
    )
    bars.invert_yaxis()
    bars.set(
        xlabel="Średnia liczba kursów pośrednio dotkniętych (95% CI)",
        title="Skutki przeniesione przez obiegi",
    )
    bars.grid(axis="x", alpha=0.3)
    fig.suptitle("Zakłócenie na wspólnym odcinku: +5 min w oknie 16:30-17:00")
    fig.savefig(output / "map.png", dpi=165)
    plt.close(fig)


def export_demo(net, network, delays, case, out, network_source, *, model):
    """Eksportuje oba warianty dla tej samej grupy bloków i tego samego ziarna."""
    loc, _, direct, _, _ = case
    blocks = set(net.trips.loc[direct, "block_key"])
    included = set(net.trips.index[net.trips.block_key.isin(blocks)])
    pair = f"m6-disruptions-{net.service_date}-{loc['id']}-s0"
    shutil.copyfile(network_source, out / "network.json")
    demo = {}
    for name, values, title in (
        ("control", delays["baseline"], "Bez zakłócenia"),
        ("incident", delays[loc["id"]], "Z zakłóceniem"),
    ):
        run = {
            "run_id": f"{pair}-{name}",
            "service_date": net.service_date,
            "seed": 0,
            "scenario_pair_id": pair,
            "scenario_name": title,
            "model_variant": model.variant,
            "model": asdict(model),
        }
        # Zachowujemy pełne przebiegi wybranych bloków, także przed incydentem.
        events = to_events(net, select_trips(net, None), values, run["run_id"], 0)
        events = events.loc[events.trip_id.isin(included)]
        rows, meta = build_positions(events, network, run, 90, TZ, 100)
        if meta["accepted_trips"] != len(included):
            raise ValueError(f"Niekompletny replay wariantu {name}.")
        write_replay(rows, meta, out, name)
        demo[name] = {
            k: meta[k] for k in ("rows", "vehicles", "accepted_trips", "t_min", "t_max")
        }
    return {"location": loc["id"], "blocks": len(blocks), "seed": 0, **demo}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("m6", "static", "protocol", "out"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--select", action="store_true")
    args = parser.parse_args()
    net, model, network, oracle, hashes = load_inputs(args.m6, args.static)
    protocol = {
        "service_date": net.service_date,
        "window_s": [START, END],
        "dose_s": DOSE_S,
        "threshold_s": THRESHOLD_S,
        "seeds": list(SEEDS),
        "separation_m": MIN_SEPARATION_M,
        "inputs_sha256": hashes,
        "locations": choose_locations(net, network),
    }
    if args.select:
        with args.protocol.open("x") as f:
            json.dump(protocol, f, indent=2, ensure_ascii=False)
            f.write("\n")
        return
    if protocol != json.loads(args.protocol.read_text()):
        raise ValueError("Wybór nie zgadza się z zamrożonym protokołem.")
    if args.out.exists():
        raise FileExistsError(args.out)
    cases = list(prepare_cases(net, protocol["locations"]))
    pairs, delays = run_pairs(net, model, oracle, cases)
    ranking = summarize(pairs, protocol["locations"])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=".city-disruptions-", dir=args.out.parent
    ) as tmp:
        result_dir = Path(tmp) / "result"
        result_dir.mkdir()
        pairs.to_csv(result_dir / "pairs.csv", index=False)
        figures(ranking, network, result_dir)
        demo_dir = result_dir / "m6_incident"
        demo_dir.mkdir()
        demo = export_demo(
            net,
            network,
            delays,
            cases[0],
            demo_dir,
            args.m6 / "replay-v1/network.json",
            model=model,
        )
        result = {
            "protocol_sha256": sha256(args.protocol),
            "ranking": ranking,
            "demo": demo,
        }
        (result_dir / "summary.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        )
        result_dir.rename(args.out)


if __name__ == "__main__":
    main()
