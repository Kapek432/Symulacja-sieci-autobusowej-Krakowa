"""Eksport liczb i figur do draftu AGH z manifestem źródeł."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.validation.report import _metric_plots, _profile_plots

VARIANT_LABELS = {
    "m3": "Pełny DES",
    "schedule": "Rozkład",
    "ar": "AR",
    "empirical": "Empiryczny",
}


def export_latex(report: Path, output: Path):
    """Eksportuje tabele raportu walidacji do plików LaTeX.

    Args:
        report: Katalog raportu walidacji z tabelami wynikowymi.
        output: Docelowy katalog artefaktu lub plik wynikowy.

    Returns:
        Katalog zawierający wygenerowane tabele LaTeX.
    """
    record = verify_snapshot(report)
    summary = pd.read_parquet(report / "compare/summary.parquet")
    frame = summary.loc[summary.metric.eq("rmse_s") & summary.comparison.eq("absolute")]
    if frame.empty:
        raise ValueError("brak RMSE w raporcie")
    output.mkdir(parents=True, exist_ok=True)
    text = "% Wygenerowano ze zweryfikowanego raportu walidacji.\n"
    if "model_mode" not in frame:
        frame = frame.assign(model_mode="unspecified")
    cohort_labels = {"valid": "dni robocze", "weekend": "weekend"}
    for (cohort, _), group in frame.groupby(["cohort", "model_mode"], sort=True):
        title = cohort_labels.get(cohort, str(cohort).replace("_", r"\_"))
        text += "\\begin{table}[H]\n\\centering\n"
        text += f"\\caption{{Średni dobowy RMSE czasu przyjazdu według linii [s] ({title}).}}\n"
        variants = [v for v in VARIANT_LABELS if v in set(group.variant)]
        text += r"\begin{tabular}{l" + "r" * len(variants) + "}\n"
        text += (
            "Linia & "
            + " & ".join(VARIANT_LABELS[v] for v in variants)
            + r" \\ \hline"
            + "\n"
        )
        for route, part in group.groupby("route_id"):
            values = part.set_index("variant").value
            formatted = [
                f"{values[v]:.2f}".replace(".", ",")
                if v in values and np.isfinite(values[v])
                else "--"
                for v in variants
            ]
            text += (
                str(route).replace("_", r"\_")
                + " & "
                + " & ".join(formatted)
                + r" \\"
                + "\n"
            )
        text += "\\end{tabular}\n\\end{table}\n"
    (output / "results.tex").write_text(text)
    used = {}
    with tempfile.TemporaryDirectory() as folder:
        staging = Path(folder)
        figures = {
            name: "rmse.png"
            for name in _metric_plots(
                frame.loc[frame.cohort.eq("valid")],
                staging,
                "compare",
                variant_labels=VARIANT_LABELS,
            )
        }
        if "compare/positions.parquet" in record["files"]:
            positions = pd.read_parquet(report / "compare/positions.parquet")
            selected = positions.loc[
                positions.cohort.eq("valid") & positions.route_id.astype(str).eq("179")
            ]
            figures.update(
                (name, "position-179.png")
                for name in _profile_plots(
                    selected, "position_bin", staging, variant_labels=VARIANT_LABELS
                )
            )
        for source, name in figures.items():
            shutil.copyfile(staging / source, output / name)
            used[name] = sha256(output / name)
    loop_source = "figures/compare-valid-179-loops.png"
    if loop_source in record["files"]:
        shutil.copyfile(report / loop_source, output / "loops-179.png")
        used["loops-179.png"] = record["files"][loop_source]
    (output / "sources.json").write_text(
        json.dumps(
            {"report_sha256": sha256(report / "snapshot.json"), "figures": used},
            indent=2,
        )
    )
    return output


def main():
    """Uruchamia interfejs wiersza poleceń modułu i zapisuje lub loguje wyniki."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    export_latex(args.report, args.output)


if __name__ == "__main__":
    main()
