"""Odczytuje zamrożone historie fitów i parametry; nie uruchamia ponownej kalibracji."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import yaml

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def history_stats(trials):
    """Mierzy poprawę w końcowej ćwiartce ustalonego budżetu i liczbę nieudanych prób."""
    ordered = trials.sort_values("number")
    values = ordered.value.to_numpy(float)
    valid = ordered.state.eq("COMPLETE").to_numpy() & np.isfinite(values)
    if not len(values) or not valid.any():
        raise ValueError("brak ukończonych prób")
    curve = np.minimum.accumulate(np.where(valid, values, np.inf))
    cut = max(1, len(curve) * 3 // 4)
    before, final = curve[cut - 1], curve[-1]
    improvement = 100 * (before - final) / max(abs(before), 1e-12)
    return {
        "attempts": len(values),
        "failed_trials": int((~valid).sum()),
        "best_value": float(final),
        "best_trial": int(
            ordered.iloc[np.argmin(np.where(valid, values, np.inf))].number
        ),
        "late_improvement_pct": float(improvement),
        "late_progress": bool(improvement > 2),
        "last16_improvement_pct": float(
            100
            * (curve[max(0, len(curve) - 17)] - final)
            / max(abs(curve[max(0, len(curve) - 17)]), 1e-12)
        ),
    }, curve


def bound_position(value, limit):
    """Wyraża pozycję parametru w przedziale liniowym lub logarytmicznym [0, 1]."""
    low, high = limit["low"], limit["high"]
    if not low - 1e-8 <= value <= high + 1e-8:
        raise ValueError("parametr poza granicami")
    if limit.get("log"):
        value, low, high = np.log([value, low, high])
    return float((value - low) / (high - low))


def run(root):
    """Sprawdza obie historie każdej ze 155 linii i dopasowanie do wybranego rejestru."""
    selected = root / "selected-model"
    verify_snapshot(selected)
    models = selected / "models"
    verify_snapshot(models)
    config = ROOT / "configs/final/v1/calibration.yaml"
    bounds = yaml.safe_load(config.read_text())["calibration"]["fit"]["bounds"]
    expected = {p.stem: p for p in (models / "routes").glob("*.yaml")}
    sources = {
        "selected_model": sha256(selected / "snapshot.json"),
        "config": sha256(config),
    }
    candidates = []
    for folder in (root / "local-fits", root / "local-retry-v1"):
        candidates.extend(folder.rglob("trials.parquet"))
    seen, histories, rejected, matched, curves = set(), [], [], {}, []
    for path in sorted({p.resolve() for p in candidates}):
        fit = path.parent
        if not fit.name.startswith("route-") or not (fit / "route.yaml").exists():
            continue
        route = fit.name.removeprefix("route-")
        if route not in expected:
            continue
        seed = next(
            int(p.name.removeprefix("seed-"))
            for p in path.parents
            if p.name.startswith("seed-") and p.name.removeprefix("seed-").isdigit()
        )
        digest = sha256(path)
        manifest = fit.parent / "snapshot.json"
        if not manifest.exists():
            manifest = fit.parent / "report/snapshot.json"
        record = json.loads(manifest.read_text())
        if record["files"].get(f"{fit.name}/trials.parquet") != digest:
            raise ValueError("historia zmieniona względem raportu fitu")
        sources[str(manifest.relative_to(ROOT))] = sha256(manifest)
        key = (route, seed, digest)
        if key in seen:
            continue
        seen.add(key)
        sources[str(path.relative_to(ROOT))] = digest
        frame = pd.read_parquet(path)
        if len(frame) != 64:
            rejected.append(
                {
                    "route_id": route,
                    "seed": seed,
                    "attempts": len(frame),
                    "path": str(path.relative_to(ROOT)),
                }
            )
            continue
        stats, curve = history_stats(frame)
        raw = yaml.safe_load((fit / "route.yaml").read_text())
        if not np.isclose(
            stats["best_value"], raw["provenance"]["best_value"], rtol=0, atol=1e-12
        ):
            raise ValueError("historia nie odpowiada parametrom")
        chosen = sha256(fit / "route.yaml") == sha256(expected[route])
        row = {"route_id": route, "seed": seed, **stats, "selected": chosen}
        histories.append(row)
        if chosen:
            matched.setdefault(route, []).append(row)
        curves.append(curve / curve[-1])
    history = pd.DataFrame(histories)
    if (
        set(matched) != set(expected)
        or not history.groupby("route_id").size().eq(2).all()
    ):
        raise ValueError("niekompletne historie dwóch restartów dla 155 linii")
    chosen = pd.DataFrame(
        [min(rows, key=lambda r: r["seed"]) for rows in matched.values()]
    )
    parameters = []
    for route, path in expected.items():
        raw = yaml.safe_load(path.read_text())["params"]
        values = {
            **{"drift." + key: value for key, value in raw["drift_s_per_min"].items()},
            **{"eta." + key: value for key, value in raw["eta"].items()},
            **{"loop." + key: value for key, value in raw["loop"].items()},
        }
        for name, value in values.items():
            position = bound_position(value, bounds[name])
            parameters.append(
                {
                    "route_id": route,
                    "parameter": name,
                    "value": value,
                    "position": position,
                    "near_low": position <= 0.05,
                    "near_high": position >= 0.95,
                }
            )
    params = pd.DataFrame(parameters)
    restart = history.groupby("route_id").best_value.agg(["min", "max"])
    restart["relative_spread_pct"] = (
        100 * (restart["max"] - restart["min"]) / restart["min"].abs().clip(lower=1e-12)
    )
    table = ROOT / "docs/benchmarks/final-v1"
    table.mkdir(parents=True, exist_ok=True)
    history.to_csv(table / "fit-histories.csv", index=False)
    chosen.to_csv(table / "fit-selected-histories.csv", index=False)
    params.to_csv(table / "fit-boundaries.csv", index=False)
    restart.reset_index().to_csv(table / "fit-restart-spread.csv", index=False)
    pd.DataFrame(rejected, columns=["route_id", "seed", "attempts", "path"]).to_csv(
        table / "fit-incomplete-history-audit.csv", index=False
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    matrix = np.array(curves)
    axes[0].plot(np.arange(1, 65), np.median(matrix, axis=0), color="#126e82")
    axes[0].fill_between(
        np.arange(1, 65),
        np.quantile(matrix, 0.25, axis=0),
        np.quantile(matrix, 0.75, axis=0),
        alpha=0.2,
    )
    axes[0].set(
        xlabel="Numer wykonanej próby",
        ylabel="Najlepszy cel / końcowe minimum",
        title="Przebieg 310 restartów lokalnych",
    )
    near = (
        params.assign(near=params.near_low | params.near_high)
        .groupby("parameter")
        .near.sum()
    )
    names = {
        "loop.l_min_s": "Minimalny postój między kursami",
        "loop.delta_sd_s": "Zmienność opóźnienia startu",
        "loop.delta_mean_s": "Średnie opóźnienie startu",
        "eta.scale_s": "Skala szumu odcinka",
        "eta.df": "Parametr ogona szumu (df)",
        "drift.szczyt_rano": "Dryf - szczyt poranny",
        "drift.szczyt_pop": "Dryf - szczyt popołudniowy",
        "drift.poza": "Dryf - poza szczytem",
    }
    axes[1].barh([names[key] for key in near.index], near.to_numpy(), color="#bc642a")
    axes[1].set(
        xlabel="Liczba linii przy granicy (5% zakresu)",
        title="Osiem parametrów w 155 wybranych modelach",
    )
    for ax in axes:
        ax.grid(alpha=0.2)
        ax.set_axisbelow(True)
    fig.tight_layout()
    figure = ROOT / "docs/figures/final-v1/fit-diagnostics.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)
    global_meta = verify_snapshot(root / "refinement-256/corridor-stability")[
        "metadata"
    ]["report"]
    sources["global_stability"] = sha256(
        root / "refinement-256/corridor-stability/snapshot.json"
    )
    layer_rows = []
    for stage, seeds in [("corridor", [40101, 40102]), ("groups", [40201, 40202])]:
        for seed in seeds:
            if stage == "corridor":
                sealed = root / "refinement-256/corridor-stability/snapshot.json"
                sealed_key = f"runs/{seed}/trials.parquet"
            else:
                sealed = root / "refinement-256/groups/report/snapshot.json"
                sealed_key = f"seed-{seed}/trials.parquet"
            path = sealed.parent / sealed_key
            digest = sha256(path)
            if json.loads(sealed.read_text())["files"].get(sealed_key) != digest:
                raise ValueError("zmieniona wspólna historia")
            sources[str(path.relative_to(ROOT))] = digest
            stats, _ = history_stats(pd.read_parquet(path))
            layer_rows.append({"stage": stage, "seed": seed, **stats})
    pd.DataFrame(layer_rows).to_csv(table / "fit-shared-histories.csv", index=False)
    near_routes = params.loc[params.near_low | params.near_high, "route_id"].nunique()
    report = [
        "# Diagnostyka końcowego dopasowania",
        "",
        "Sprawdziliśmy historie dwóch restartów lokalnych każdej ze 155 linii oraz osiem parametrów wybranego modelu. Wszystkie dane celu pochodzą z CALIB. Diagnostyka opisuje ukończoną kalibrację; nie zmienia parametrów ani budżetów po ocenie TEST.",
        "",
        f"Potwierdzono {len(history)} pełnych restartów po 64 próby. Najlepsze rozwiązanie znaleziono w ostatnich 16 próbach na {int(chosen.best_trial.ge(48).sum())} z {len(chosen)} linii. Poprawę celu powyżej 2% w ostatniej ćwiartce budżetu ma {int(chosen.late_progress.sum())} wybranych historii. To sygnał ograniczenia budżetu, a nie dowód, że dalsze próby poprawiłyby błąd na nowych danych.",
        "",
        "![Przebieg optymalizacji i parametry przy granicach](../figures/final-v1/fit-diagnostics.png)",
        "",
        "Na lewym wykresie mediana i środkowe 50% historii pokazują najlepszy dotychczasowy cel podzielony przez końcowe minimum tego restartu. Wartość 1 oznacza znalezienie końcowego rozwiązania danej historii. Cel jest ważoną odległością statystyk kalibracyjnych, nie RMSE czasu przyjazdu. Historie różnych linii nie są porównywane przez surową wartość celu.",
        "",
        f"Co najmniej jeden parametr mieści się w skrajnych 5% zakresu na {near_routes} liniach. Dla parametrów logarytmicznych odległość liczymy w skali logarytmicznej. Taki wynik może wskazywać ograniczenie przyjętego zakresu lub słabą identyfikację; sam nie rozstrzyga poprawności modelu. Granic nie rozszerzamy na podstawie wyników TEST.",
        "",
        "## Wspólne warstwy i restarty",
        "",
        "| Warstwa | Seed optymalizacji | Próby | Najlepsza próba (od zera) | Poprawa w ostatniej ćwiartce [%] |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in layer_rows:
        report.append(
            f"| {row['stage']} | {row['seed']} | {row['attempts']} | {row['best_trial']} | {row['late_improvement_pct']:.2f} |"
        )
    report += [
        "",
        "Tabela wspólnych warstw stosuje końcową ćwiartkę budżetu: 64 próby dla fitu wspólnego i 24 dla grup. Wcześniejsza bramka dalszego rozszerzenia wspólnego fitu sprawdzała ostatnie 16 prób; po 256 nie wykazała poprawy w tym krótszym oknie. Kolumna last16_improvement_pct zachowuje tę odrębną kontrolę w danych źródłowych.",
        "",
        "Wspólny fit rozszerzono przed TEST z 128 do 256 prób po wcześniej określonym sygnale późnej poprawy. Zachowany raport stabilności wskazuje rozrzut parametrów między restartami. Nie jest to przedział niepewności parametrów ani dowód zbieżności. Grupy korzystają z dwóch budżetów po 96 prób.",
        "",
        f"Mediana względnej różnicy najlepszego celu między lokalnymi restartami wynosi {restart.relative_spread_pct.median():.1f}%. Rozrzut celu i rozrzut parametrów opisują różne cechy problemu. Z dwóch restartów nie można wyznaczyć wiarygodnego przedziału identyfikacji ośmiu parametrów.",
        "",
        f"W audycie znaleziono {len(rejected)} wcześniejszych historii bez pełnego budżetu; tabela zachowuje ich ślady. Nie wliczamy ich do 310 zaakceptowanych restartów. Kontrolowane ponowienia 290/608 i ich przyczyny są zapisane w dokumentacji zamrożenia.",
        "",
        "[Historie restartów](../benchmarks/final-v1/fit-histories.csv), [wybrane historie](../benchmarks/final-v1/fit-selected-histories.csv), [parametry i odległości od granic](../benchmarks/final-v1/fit-boundaries.csv), [rozrzut restartów](../benchmarks/final-v1/fit-restart-spread.csv).",
        "",
    ]
    path = ROOT / "docs/results/FINAL_DIAGNOSTYKA_DOPASOWANIA.md"
    path.write_text("\n".join(report))
    proof = {
        "sources": sources,
        "producer_sha256": sha256(Path(__file__)),
        "routes": len(chosen),
        "accepted_restarts": len(history),
        "near_bound_routes": near_routes,
        "selected_late_progress": int(chosen.late_progress.sum()),
        "global_flags": global_meta.get("flags"),
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (table / "fit-diagnostics-complete.json").write_text(
        json.dumps(proof, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    run(parser.parse_args().root.resolve())
