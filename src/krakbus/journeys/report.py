"""Sparowane metryki planowego czasu podróży i sprawdzalny raport wyników."""

import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.journeys.inputs import VARIANTS, _fingerprint, file_sha
from krakbus.journeys.runner import query_grid


def summarize(
    results: pd.DataFrame, *, equal_time_tolerance_s: float | None = None
) -> pd.DataFrame:
    """Porównuje sparowane podróże, rozdzielając wszystkie stany osiągalności.

    Args:
        results: Wiersz na query_id/variant; wymagane day, relation_id, role,
            status, total_s, walk_s, wait_s, ride_s i transfers. Braki mają NaN,
            a nie zastępcze zero. Czasy wejściowe i delty są w sekundach.
        equal_time_tolerance_s: Jawna tolerancja remisu [s], np. z zamrożenia;
            None używa bieżącej konfiguracji tylko dla samodzielnego wywołania.

    Returns:
        Wiersz dzień/relacja/wariant względem baseline, z licznikami osiągalności,
        udziałami, p10/medianą/p90 delty oraz medianą różnicy przesiadek.
        Udziały i delty liczone wyłącznie dla wspólnie osiągalnych przypadków.

    Raises:
        ValueError: Niepełne sparowanie, duplikat, nieznany status, niespójna
            metryka lub różne oznaczenia tej samej relacji między wariantami.
    """
    required = {
        "query_id",
        "variant",
        "day",
        "relation_id",
        "role",
        "status",
        "total_s",
        "walk_s",
        "wait_s",
        "ride_s",
        "transfers",
    }
    if (
        not required <= set(results)
        or results.empty
        or results.duplicated(["query_id", "variant"]).any()
        or set(results.variant) != set(VARIANTS)
    ):
        raise ValueError("Niepoprawna lub niepełna tabela wyników")
    frame = results.copy()
    if not set(frame.status) <= {"found", "no_connection"}:
        raise ValueError("Nieznany status połączenia")
    for column in ["total_s", "walk_s", "wait_s", "ride_s", "transfers"]:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
        if frame.loc[frame.status.eq("no_connection"), column].notna().any():
            raise ValueError("Brak połączenia nie może mieć zastępczej metryki")
        values = frame.loc[frame.status.eq("found"), column]
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError("Nieskończona lub ujemna metryka podróży")
    found = frame.loc[frame.status.eq("found")]
    if (
        (found.walk_s + found.wait_s + found.ride_s - found.total_s).abs() > 1e-6
    ).any():
        raise ValueError("Niezgodne składniki czasu")
    for _, group in frame.groupby("query_id"):
        if set(group.variant) != set(VARIANTS) or any(
            group[c].nunique(dropna=False) != 1 for c in ["day", "relation_id", "role"]
        ):
            raise ValueError("Niesparowane identyfikatory zapytań")
    tolerance = equal_time_tolerance_s
    if tolerance is None:
        tolerance = yaml.safe_load(DEFAULT_CONFIG.read_text())["journeys"][
            "equal_time_tolerance_s"
        ]
    if (
        not isinstance(tolerance, (int, float))
        or not np.isfinite(tolerance)
        or tolerance < 0
    ):
        raise ValueError("Niepoprawna tolerancja remisu")
    rows = []
    for (day, relation, role), group in frame.groupby(
        ["day", "relation_id", "role"], sort=True
    ):
        baseline = group.loc[group.variant.eq("baseline")].set_index("query_id")
        for variant in VARIANTS[1:]:
            other = (
                group.loc[group.variant.eq(variant)]
                .set_index("query_id")
                .loc[baseline.index]
            )
            a = baseline.status.eq("found")
            b = other.status.eq("found")
            both = a & b
            delta = other.loc[both, "total_s"] - baseline.loc[both, "total_s"]
            transfer_delta = (
                other.loc[both, "transfers"] - baseline.loc[both, "transfers"]
            )
            metrics = {
                "p10_delta_s": None,
                "median_delta_s": None,
                "p90_delta_s": None,
                "median_delta_min": None,
                "share_faster": None,
                "share_equal": None,
                "share_slower": None,
                "median_transfer_delta": None,
            }
            if len(delta):
                q = delta.quantile([0.1, 0.5, 0.9])
                metrics.update(
                    p10_delta_s=float(q.loc[0.1]),
                    median_delta_s=float(q.loc[0.5]),
                    p90_delta_s=float(q.loc[0.9]),
                    median_delta_min=float(q.loc[0.5]) / 60,
                    share_faster=float((delta < -tolerance).mean()),
                    share_equal=float((delta.abs() <= tolerance).mean()),
                    share_slower=float((delta > tolerance).mean()),
                    median_transfer_delta=float(transfer_delta.median()),
                )
            rows.append(
                {
                    "day": day,
                    "relation_id": relation,
                    "role": role,
                    "variant": variant,
                    "n_queries": len(baseline),
                    "n_both": int(both.sum()),
                    "n_only_baseline": int((a & ~b).sum()),
                    "n_only_variant": int((~a & b).sum()),
                    "n_neither": int((~a & ~b).sum()),
                    **metrics,
                }
            )
    return pd.DataFrame(rows)


def write_report(output: Path) -> None:
    """Sprawdza partycje i zapisuje raport, CSV oraz wykresy bez wnioskowania o popycie.

    Args:
        output: Katalog zakończonego run_comparison, zawierający run.json.

    Raises:
        ValueError: Brak partycji, błędny SHA, niesparowany wynik albo brak pochodzenia.
    """
    output = Path(output)
    run = json.loads((output / "run.json").read_text())
    protocol = run.get("protocol")
    if run.get("schema") != "s83-run-v1" or protocol is None:
        raise ValueError("Brak pochodzenia wyników")
    original = run.get("input_manifest", {})
    if (
        original.get("fingerprint") != run.get("fingerprint")
        or _fingerprint({k: v for k, v in original.items() if k != "fingerprint"})
        != run.get("fingerprint")
        or original.get("protocol") != protocol
        or original.get("budgets") != run.get("budgets")
    ):
        raise ValueError("Parametry lub pochodzenie wyniku różnią się od zamrożenia")
    expected = {f"{d}-{v}" for d in protocol["days"] for v in VARIANTS}
    if set(run["partitions"]) != expected:
        raise ValueError("Niekompletny przebieg")
    frames = []
    query_ids = {v["query_id"] for v in query_grid(protocol)}
    for key, entry in run["partitions"].items():
        path = output / entry["file"]
        if not path.is_file() or file_sha(path) != entry["sha256"]:
            raise ValueError("Niezgodna partycja wyników")
        frame = pd.read_parquet(path)
        day, variant = key[:10], key[11:]
        wanted = {v for v in query_ids if v.startswith(day + ":")}
        if (
            set(frame.query_id) != wanted
            or len(frame) != len(wanted)
            or set(frame.variant) != {variant}
            or set(frame.day) != {day}
            or set(frame["mode"]) != {run["mode"]}
        ):
            raise ValueError("Partycja nie odpowiada protokołowi")
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    summary = summarize(data, equal_time_tolerance_s=protocol["equal_time_tolerance_s"])
    summary.to_csv(output / "summary.csv", index=False)
    # Wykresy naukowe są samodzielnymi plikami, a ich wartości pozostają w CSV.
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    names = {
        "baseline": "Obecna oferta",
        "new_line": "Nowa linia",
        "strengthening": "Wzmocnienie 139/124",
    }
    lines = [
        "# Planowe porównanie czasu podróży",
        "",
        f"Tryb: {run['mode']}. Fingerprint wejść: `{run['fingerprint']}`.",
        "",
    ]
    if run["mode"] == "smoke":
        lines += [
            "Dane smoke nie są wynikiem porównania dla Krakowa ani podstawą wniosków pasażerskich.",
            "",
        ]
    lines += [
        "Delta oznacza wariant minus baseline; ujemna wartość oznacza skrócenie czasu. Statystyki dotyczą wspólnie osiągalnych zapytań. Brak połączenia jest osobną kategorią, bez zastępczego zera.",
        "",
        "Wynik jest planowy, bez modelu popytu, zapełnienia i losowych opóźnień. Założenia postoju, oznaczenia słupka Dworca i wersji geometrii pozostają warunkami interpretacji. Pełny manifest wejść zapisano w input-manifest.json.",
        "",
    ]
    figures = {}
    for (day, relation), part in data.groupby(["day", "relation_id"], sort=True):
        tag = day + "-" + hashlib.sha256(relation.encode()).hexdigest()[:10]
        part.to_csv(output / (tag + "-values.csv"), index=False)
        fig, ax = plt.subplots(figsize=(9, 4))
        for variant in VARIANTS:
            values = part.loc[part.variant.eq(variant)].sort_values("departure_s")
            x = pd.to_datetime(values.departure_s, unit="s", utc=True).dt.tz_convert(
                "Europe/Warsaw"
            )
            ax.plot(
                x,
                values.total_s / 60,
                label=f"{names[variant]} ({int(values.status.eq('found').sum())}/{len(values)})",
                marker="." if len(values) < 5 else None,
            )
        if part.departure_s.nunique() == 1:
            center = pd.to_datetime(part.departure_s.iloc[0], unit="s", utc=True)
            ax.set_xlim(
                center - pd.Timedelta(minutes=2), center + pd.Timedelta(minutes=2)
            )
            ax.xaxis.set_major_locator(mdates.MinuteLocator(interval=1))
        ax.xaxis.set_major_formatter(
            mdates.DateFormatter("%H:%M", tz=ZoneInfo("Europe/Warsaw"))
        )
        prefix = "Smoke - dane syntetyczne: " if run["mode"] == "smoke" else ""
        ax.set(
            title=prefix + str(relation) + " (" + day + ")",
            xlabel="Początek podróży - czas lokalny",
            ylabel="Całkowity czas podróży [min]",
        )
        ax.grid(alpha=0.2)
        ax.legend(title="Osiągalne / wszystkie zapytania")
        fig.tight_layout()
        image = tag + ".png"
        fig.savefig(output / image, dpi=140)
        plt.close(fig)
        figures[image] = file_sha(output / image)
        # Składniki porównujemy na identycznym zbiorze osiągalnym we wszystkich
        # ofertach, żeby brak połączenia nie udawał zerowego czasu składnika.
        counts = part.loc[part.status.eq("found")].groupby("query_id").variant.nunique()
        shared = set(counts.loc[counts.eq(len(VARIANTS))].index)
        component_rows = []
        for variant in VARIANTS:
            subset = part.loc[part.variant.eq(variant) & part.query_id.isin(shared)]
            component_rows.append(
                {
                    "variant": variant,
                    "n_shared": len(shared),
                    **{
                        c + "_min": float(subset[c + "_s"].mean() / 60)
                        if len(shared)
                        else None
                        for c in ["walk", "wait", "ride"]
                    },
                }
            )
        components = pd.DataFrame(component_rows)
        components.to_csv(output / (tag + "-components.csv"), index=False)
        fig, ax = plt.subplots(figsize=(9, 4))
        if shared:
            bottom = np.zeros(len(VARIANTS))
            for field, label, color in [
                ("walk", "Marsz", "#63a375"),
                ("wait", "Oczekiwanie", "#e5a83b"),
                ("ride", "Jazda", "#3e7cb1"),
            ]:
                values = components[field + "_min"].to_numpy()
                ax.bar(
                    [names[v] for v in VARIANTS],
                    values,
                    bottom=bottom,
                    label=label,
                    color=color,
                )
                bottom += values
            ax.legend()
        else:
            ax.text(
                0.5,
                0.5,
                "Brak zapytań osiągalnych we wszystkich ofertach",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
            ax.set_xticks([])
            ax.set_yticks([])
        ax.set(
            title=prefix + "Składniki czasu - " + str(relation),
            ylabel="Średni czas [min]",
        )
        ax.text(
            0.5,
            -0.19,
            f"Wspólny zbiór zapytań: {len(shared)}",
            ha="center",
            transform=ax.transAxes,
        )
        fig.tight_layout()
        component_image = tag + "-components.png"
        fig.savefig(output / component_image, dpi=140)
        plt.close(fig)
        figures[component_image] = file_sha(output / component_image)
        lines += [f"## {relation} - {day}", ""]
        for row in summary.loc[
            summary.day.eq(day) & summary.relation_id.eq(relation)
        ].itertuples(index=False):
            median = (
                "brak"
                if pd.isna(row.median_delta_min)
                else f"{row.median_delta_min:.2f} min"
            )
            lines += [
                f"{names[row.variant]}: wspólnie osiągalne {row.n_both}; tylko baseline {row.n_only_baseline}; tylko wariant {row.n_only_variant}; brak w obu {row.n_neither}. Mediana delty: {median}.",
                "",
            ]
        lines += [
            f"![Czas podróży]({image})",
            "",
            f"![Składniki czasu]({component_image})",
            "",
        ]
    lines += [
        "## Budżet i parametry",
        "",
        json.dumps(run["budgets"], ensure_ascii=False, sort_keys=True),
        "",
        json.dumps(protocol["limits"], ensure_ascii=False, sort_keys=True),
        "",
    ]
    (output / "report.md").write_text("\n".join(lines))
    (output / "input-manifest.json").write_text(
        json.dumps(run["input_manifest"], ensure_ascii=False, indent=2) + "\n"
    )
    manifest = {
        "input_fingerprint": run["fingerprint"],
        "figures": figures,
        "summary_sha256": file_sha(output / "summary.csv"),
        "report_sha256": file_sha(output / "report.md"),
        "partition_sha256": {k: v["sha256"] for k, v in run["partitions"].items()},
    }
    (output / "report-sources.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
