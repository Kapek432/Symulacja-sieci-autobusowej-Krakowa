"""Wykres jednej zamrożonej pary pokazu 179; bez ponownej symulacji."""

import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
KEY = ["service_date", "vehicle_id", "trip_id", "stop_sequence", "stop_id"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def match_events(base, shock):
    """Pełne dopasowanie zdarzeń, bez utraty brakujących lub duplikatów."""
    if base[KEY].isna().any().any() or shock[KEY].isna().any().any():
        raise ValueError("brak identyfikatora zdarzenia")
    joined = base.merge(
        shock, on=KEY, suffixes=("_base", "_shock"),
        how="outer", validate="one_to_one", indicator=True,
    )
    if not joined["_merge"].eq("both").all():
        raise ValueError("różne zbiory zdarzeń")
    for column in ["arr_s", "dep_s", "seed", "route_id", "direction_id"]:
        if not joined[f"{column}_base"].eq(joined[f"{column}_shock"]).all():
            raise ValueError(f"niespójne {column}")
    for column in ["arr_delay_s_base", "arr_delay_s_shock"]:
        if not np.isfinite(joined[column]).all():
            raise ValueError("nieskończone opóźnienie")
    joined["effect_s"] = joined.arr_delay_s_shock - joined.arr_delay_s_base
    return joined.sort_values(["arr_s_base", "trip_id", "stop_sequence"])


def main():
    evidence = json.loads((ROOT / "docs/benchmarks/unity_scenarios_2026-10-23.json").read_text())
    inputs, events, metas = {}, {}, {}
    for name in ["base", "plus120"]:
        expected = evidence["variants"][name]
        folder = ROOT / "data/processed/sim" / expected["run_id"]
        for filename, key in [("events.parquet", "events_sha256"), ("run.json", "run_sha256")]:
            path = folder / filename
            if digest(path) != expected[key]:
                raise ValueError(f"SHA niezgodne z zatwierdzonym eksportem: {path}")
            inputs[str(path.relative_to(ROOT))] = digest(path)
        events[name] = pd.read_parquet(folder / "events.parquet")
        metas[name] = json.loads((folder / "run.json").read_text())
    for key in ["scenario_pair_id", "service_date", "seed", "model", "gtfs_versions", "model_config_sha256"]:
        if metas["base"][key] != metas["plus120"][key]:
            raise ValueError(f"przebiegi nie tworzą pary: {key}")
    for name, frame in events.items():
        meta = metas[name]
        if not frame.run_id.eq(meta["run_id"]).all():
            raise ValueError("run_id zdarzeń nie odpowiada metadanym")
    d = match_events(events["base"], events["plus120"])
    affected = d[d.effect_s.abs() > 1e-6]
    vehicle = "20261013_1|179-14"
    trips = d[d.vehicle_id.eq(vehicle)].groupby("trip_id").arr_s_base.min().sort_values()
    trip = affected[affected.vehicle_id.eq(vehicle)].trip_id.unique().item()
    next_trip = trips.index[trips.index.get_loc(trip) + 1]
    current = d[d.trip_id.eq(trip) & d.stop_sequence.ge(16)].copy()
    following = d[d.trip_id.eq(next_trip)].head(3).copy()
    shown = pd.concat([current, following], ignore_index=True)
    network_path = ROOT / "unity/Assets/StreamingAssets/data/des_179/network.json"
    if digest(network_path) != evidence["variants"]["base"]["network_sha256"]:
        raise ValueError("network.json ma inną treść niż zatwierdzony eksport")
    inputs[str(network_path.relative_to(ROOT))] = digest(network_path)
    stops = {s["stop_id"]: s["name"] for s in json.loads(network_path.read_text())["stops"]}
    labels = [stops[str(s)].replace(" ", "\n", 1) for s in shown.stop_id]
    x = np.arange(len(shown))
    boundary = len(current) - .5
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    for column, label, color, marker in [("arr_delay_s_base", "Bazowy", "#1670a5", "o"), ("arr_delay_s_shock", "Zakłócenie +120 s", "#bf4d18", "D")]:
        for start, end in [(0, len(current)), (len(current), len(shown))]:
            axes[0].plot(x[start:end], shown[column].iloc[start:end], label=label if start == 0 else None, color=color, marker=marker, lw=2)
    axes[0].set_ylabel("Opóźnienie przyjazdu [s]")
    axes[0].legend(loc="upper left")
    axes[0].set_title("Linia 179 · blok 179-14 · 14.10.2026 · seed 0", loc="left", fontsize=17, pad=28)
    axes[0].text(.01, 1.025, "Końcowe przystanki kursu 07:02–07:42 → początek kolejnego kursu 07:52", transform=axes[0].transAxes)
    for start, end in [(0, len(current)), (len(current), len(shown))]:
        axes[1].plot(x[start:end], shown.effect_s.iloc[start:end], color="#6c468e", marker="o", lw=2)
    axes[1].set_ylabel("Różnica względem\nbazowego [s]")
    axes[1].set_yticks([0, 60, 120])
    axes[1].set_ylim(-12, 145)
    for ax in axes:
        ax.axvline(boundary, color="#555555", ls="--", lw=1)
        ax.axvspan(boundary, len(shown) - .5, color="#d7e9e2", alpha=.4)
        ax.grid(axis="y", alpha=.25)
    axes[0].annotate("Następny kurs\n(po postoju na pętli)", xy=(boundary + .15, .98), xycoords=("data", "axes fraction"), va="top", fontsize=10)
    shock_index = shown.index[shown.stop_id.eq("11248")][0]
    axes[1].annotate("+120 s na Konopnickiej → Jubilat", xy=(shock_index, 120), xytext=(.02, .94), textcoords="axes fraction", arrowprops={"arrowstyle": "->", "color": "#555555"}, fontsize=10, va="top")
    axes[1].set_xticks(x, labels, rotation=35, ha="right", fontsize=9)
    axes[1].set_xlabel("Kolejne przyjazdy — równy odstęp na osi nie oznacza równego czasu przejazdu")
    fig.text(.08, .025, "Jedna sparowana realizacja chronological-v1 (minimum odcinka 1 s). Parametry wymagają ponownej oceny kalibracji.\nPunkty oznaczają dyskretne przyjazdy; przerwa między kursami nie jest interpolowana.\nBrak dodatkowego opóźnienia w kolejnym kursie nie oznacza braku opóźnienia bezwzględnego.", fontsize=10, color="#444444")
    fig.subplots_adjust(left=.08, right=.98, top=.86, bottom=.25, hspace=.2)
    out = ROOT / "docs/figures"
    out.mkdir(exist_ok=True)
    for suffix in ["png", "pdf"]:
        fig.savefig(out / f"scenario_179_plus120.{suffix}", dpi=150)
    report = {
        "base_commit": "0b7a1e98049368d3a91b8e95c29a24099cf6db42",
        "scenario_pair_id": metas["base"]["scenario_pair_id"],
        "input_sha256": inputs,
        "matched_arrivals": len(d), "changed_arrivals": len(affected),
        "changed_trips": int(affected.trip_id.nunique()),
        "max_effect_s": float(d.effect_s.max()),
        "vehicle_id": vehicle, "trip_id": trip, "next_trip_id": next_trip,
        "next_trip_max_abs_effect_s": float(d[d.trip_id.eq(next_trip)].effect_s.abs().max()),
        "following_trips_by_vehicle": {
            str(v): {"cutoff_s": float(g.arr_s_base.max()), "events": len(rest), "max_abs_effect_s": float(rest.effect_s.abs().max())}
            for v, g in affected.groupby("vehicle_id")
            for rest in [d[d.vehicle_id.eq(v) & ~d.trip_id.isin(g.trip_id) & d.arr_s_base.gt(g.arr_s_base.max())]]
        },
        "shown_events": shown[[*KEY, "arr_s_base", "arr_delay_s_base", "arr_delay_s_shock", "effect_s"]].to_dict("records"),
        "scope": "Illustrative paired seed 0; no statistical efficacy or recalibration claim; discrete arrival events, not continuous motion.",
    }
    (ROOT / "docs/benchmarks/meeting_scenario_179_2026-10-24.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(f"Matched {len(d)}; changed {len(affected)} arrivals in {affected.trip_id.nunique()} trips; next trip effect {report['next_trip_max_abs_effect_s']} s")


if __name__ == "__main__":
    main()
