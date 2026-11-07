"""Raport S6 z integralnych partycji, z zachowaniem braku oferty i wsparcia."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.scenarios.new_line_metrics import paired_new_line_summary
from krakbus.validation.artifacts import completed_partition


def render_new_line_report(output: Path) -> dict[str, Path]:
    """Tworzy podsumowanie par i figury z zaliczonego smoke lub full.

    Args:
        output: Artefakt S6 z run.json, checks.json i kompletem niezmiennych partycji.

    Returns:
        Ścieżki report, summary, figure i sources w podkatalogu report.

    Raises:
        ValueError: Niekompletny lub uszkodzony artefakt, brak baseline lub wyników.
    """
    output = Path(output)
    run = output / "run.json"
    identity = json.loads(run.read_text())["identity"]
    checks = json.loads((output / "checks.json").read_text())
    if not checks.get("complete") or checks["run_sha256"] != sha256(run):
        raise ValueError("niekompletny artefakt S6")
    for key in checks["partitions"]:
        if not completed_partition(output, key):
            raise ValueError("niekompletna partycja S6")
    paths = [
        output / "partitions" / k / "metrics.parquet"
        for k in checks["partitions"]
        if (output / "partitions" / k / "metrics.parquet").exists()
    ]
    if not paths:
        raise ValueError("brak wyników S6")
    metrics = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    expanded = []
    for h in identity["settings"]["headways_s"]:
        for bundle in identity["settings"]["model_bundles"]:
            for offer in ("baseline", "strengthening", "new_line"):
                part = metrics.loc[metrics.offer.eq(offer)]
                if offer != "baseline":
                    part = part.loc[part.headway_s.eq(h)]
                if offer == "new_line":
                    part = part.loc[part.model.eq(bundle)]
                expanded.append(part.assign(headway_s=h, model=bundle))
    joined = pd.concat(expanded, ignore_index=True)
    summaries = []
    for state, frame in joined.groupby("state"):
        summaries.append(
            paired_new_line_summary(
                frame.drop(columns="state"),
                resamples=identity["settings"]["bootstrap_resamples"],
                seed=identity["settings"]["bootstrap_seed"],
            ).assign(state=state)
        )
    summary = pd.concat(summaries, ignore_index=True)
    dest = output / "report"
    dest.mkdir(exist_ok=True)
    files = {
        key: dest / name
        for key, name in [
            ("report", "report.md"),
            ("summary", "paired-summary.csv"),
            ("figure", "koszt-oferty.png"),
            ("sources", "sources.json"),
            ("absolute", "absolute-offer.csv"),
            ("routes", "route-summary.csv"),
            ("waiting_figure", "oczekiwanie-nowej-linii.png"),
        ]
    }
    summary.to_csv(files["summary"], index=False)
    absolute_keys = ["state", "offer", "model", "headway_s", "relation"]
    numeric = [
        c
        for c in joined.select_dtypes(include="number").columns
        if c not in {"rep", "headway_s"}
    ]
    daily = joined.groupby([*absolute_keys, "day"])[numeric].mean()
    absolute = daily.groupby(absolute_keys).mean().reset_index()
    absolute.to_csv(files["absolute"], index=False)
    route_frames = [
        pd.read_parquet(output / "partitions" / k / "routes.parquet")
        for k in checks["partitions"]
        if (output / "partitions" / k / "routes.parquet").exists()
    ]
    route_rows = pd.concat(route_frames, ignore_index=True)
    route_keys = ["offer", "model", "headway_s", "route_id"]
    route_numeric = [
        c
        for c in route_rows.select_dtypes(include="number").columns
        if c not in {"rep", "headway_s"}
    ]
    route_daily = route_rows.groupby([*route_keys, "day"])[route_numeric].mean()
    route_summary = route_daily.groupby(route_keys).mean().reset_index()
    route_summary.to_csv(files["routes"], index=False)
    resources = pd.read_parquet(output / "partitions/plans/resources.parquet")
    titles = ["Koszt dodatkowej oferty - zajęcie bloków"]
    fig, ax = plt.subplots(figsize=(9, 5))
    for offer, label in [
        ("new_line", "Nowa linia"),
        ("strengthening", "Wzmocnienie 139/124"),
    ]:
        table = (
            resources.loc[resources.offer.eq(offer)]
            .groupby("headway_s")
            .occupied_hours.mean()
            .sort_index()
        )
        ax.plot(table.index / 60, table.values, marker="o", label=label)
    ax.set(
        title=titles[0],
        xlabel="Odstęp nowej linii [min]",
        ylabel="Dodatkowe pojazdogodziny / dzień",
    )
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(files["figure"], dpi=160)
    plt.close(fig)
    titles.append("Bezpośrednia oferta nowej linii - oczekiwanie na pełnej relacji")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, relation, label in zip(
        axes,
        ["10065>11514", "11514>10064"],
        ["Miasteczko AGH do Areny", "Arena do Miasteczka AGH"],
        strict=True,
    ):
        part = absolute.loc[
            absolute.state.eq("realized")
            & absolute.offer.eq("new_line")
            & absolute.relation.eq(relation)
        ]
        for bundle, group in part.groupby("model"):
            group = group.sort_values("headway_s")
            ax.plot(group.headway_s / 60, group.W_s / 60, marker="o", label=str(bundle))
        ax.set(
            title=label,
            xlabel="Odstęp startów [min]",
            ylabel="W w pokryciu odstępów [min]",
        )
        ax.grid(alpha=0.25)
        if not part.empty:
            ax.legend(title="Przeniesiony model")
    fig.suptitle(titles[-1])
    fig.tight_layout()
    fig.savefig(files["waiting_figure"], dpi=160)
    plt.close(fig)
    sources = {
        "run_sha256": sha256(run),
        "mode": identity["mode"],
        "titles": titles,
        "inputs": identity["inputs"],
        "models": identity["models"],
        "partitions": {
            k: sha256(output / "partitions" / k / "snapshot.json")
            for k in checks["partitions"]
        },
    }
    files["sources"].write_text(json.dumps(sources, ensure_ascii=False, indent=2))
    mismatch = resources.loc[resources.offer.eq("strengthening"), "budget_matched"]
    text = f"""# S6 - nowa linia przez Miasteczko AGH i Arenę

Etap: {identity["mode"]}. Dni: {", ".join(identity["days"])}. SHA run.json: `{sha256(run)}`.

Kontekst warunkowy: gamma=0, min_travel_s=1; parametry przeniesione z grupy frequent oraz lokalnych modeli dawców, bez kalibracji nowej linii. Bez modelu popytu, przesiadek i kongestii nie wyznaczamy liczby pasażerów ani korzyści całego systemu. Smoke służy wyłącznie kontroli wykonania, nie ocenie efektu naukowego.

W_s opisuje pełne odstępy między odjazdami w oknie 7-19. Brak odstępu lub bezpośredniej oferty pozostaje NaN, a nie zerem; zakres pokrycia raportujemy w metrykach. Sparowane różnice mają równą wagę dni i nie zastępują brakujących dni zerami.

Dopasowanie kosztu w granicy 5%: {int(mismatch.fillna(False).sum())}/{len(mismatch)} planów wzmocnienia. Szczegóły i rzeczywiste koszty: partitions/plans/resources.parquet. Zachłanna liczba bloków nie jest dowodem minimalnej floty. Dojazdy z zajezdni i rezerwa poza blokiem nie są wliczone.

Kontrole: maksymalna różnica trajektorii oryginałów {checks["original_trajectory_max_error_s"]:.9g} s, wszystkie partycje zweryfikowane. Podsumowanie par i 95% CI: paired-summary.csv; metryki relacji i linii w partycjach dnia/replikacji. CI ze smoke nie stanowi analizy niepewności docelowego eksperymentu.

Zestawienie absolutnej oferty według kierunku, modelu i częstotliwości: absolute-offer.csv (W_s, CV, liczebności i zakres pokrycia). Zestawienie niezawodności i czasów przejazdu linii: route-summary.csv. Oba zestawienia najpierw uśredniają replikacje w dniu, potem równo ważą dni. Braki pozostają jawne, nie zastępujemy ich zerami.

![Koszt oferty](koszt-oferty.png)

![Oczekiwanie nowej linii](oczekiwanie-nowej-linii.png)
"""
    files["report"].write_text(text)
    return files


def main():
    """Generuje raport z istniejącego artefaktu S6 wskazanego przez --output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    render_new_line_report(args.output)


if __name__ == "__main__":
    main()
