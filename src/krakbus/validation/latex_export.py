"""Eksport liczb i figur do draftu AGH z manifestem źródeł."""

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot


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
    text = "% Generated from verified M4 report; do not edit.\n"
    if "model_mode" not in frame:
        frame = frame.assign(model_mode="unspecified")
    for (cohort, mode), group in frame.groupby(["cohort", "model_mode"], sort=True):
        title = str(cohort).replace("_", r"\_")
        text += r"\paragraph{Kohorta: " + title + "} Jednostka: sekundy.\n"
        variants = [
            v for v in ("m3", "schedule", "ar", "empirical") if v in set(group.variant)
        ]
        text += r"\begin{center}\begin{tabular}{l" + "r" * len(variants) + "}\n"
        text += "Linia & " + " & ".join(variants) + r" \\ \hline" + "\n"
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
        text += "\\end{tabular}\\end{center}\n"
    (output / "results.tex").write_text(text)
    exports = {
        "figures/compare-valid-rmse_s.png": "rmse.png",
        "figures/valid-179-position_bin.png": "position-179.png",
        "figures/compare-valid-179-loops.png": "loops-179.png",
    }
    used = {}
    for source, name in exports.items():
        if source in record["files"]:
            shutil.copyfile(report / source, output / name)
            used[name] = record["files"][source]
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
