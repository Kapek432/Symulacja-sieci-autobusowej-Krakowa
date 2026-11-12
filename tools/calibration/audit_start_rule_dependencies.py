"""Zapisuje wykaz kodu, raportów i scen wymagających kontroli po zmianie startów."""

import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CALLS = {
    "run_fast",
    "run_simpy",
    "run_chronological",
    "run_chronological_interactions",
    "run_interactions",
    "run_operational",
    "simulate",
    "grid_delays",
}
code = []
for folder in ["src/krakbus", "tools"]:
    for path in sorted((ROOT / folder).rglob("*.py")):
        tree = ast.parse(path.read_text())
        calls = []
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in CALLS
            ):
                calls.append({"function": node.func.id, "line": node.lineno})
        if calls:
            code.append(
                {
                    "path": str(path.relative_to(ROOT)),
                    "calls": sorted(calls, key=lambda row: row["line"]),
                }
            )
reports = []
for path in sorted((ROOT / "docs/results").glob("*.md")):
    if path.name in ["README.md", "PRZELICZENIE_STARTOW_DES.md"]:
        continue
    text = path.read_text()
    unchanged = path.name == "RANKING_OPOZNIEN_GPS.md"
    assets = sorted(set(re.findall(r"!?\[[^\]]*\]\(([^)#]+)", text)))
    reports.append(
        {
            "path": str(path.relative_to(ROOT)),
            "status": "unchanged_observations_only"
            if unchanged
            else "historical_pending_review",
            "references": assets,
        }
    )
scenes = []
for path in sorted((ROOT / "unity/Assets/Scenes").glob("*.unity")):
    refs = sorted(
        set(
            re.findall(
                r"^\s*(?:positionsFile|file): (.+\.jsonl)\s*$", path.read_text(), re.MULTILINE
            )
        )
    )
    if refs:
        des = any("des_" in value or value.startswith(("m6_", "s6_")) for value in refs)
        scenes.append(
            {
                "path": str(path.relative_to(ROOT)),
                "status": "pending_des_export" if des else "unchanged_gps",
                "replays": refs,
            }
        )
tex = [
    str(path.relative_to(ROOT))
    for path in sorted((ROOT / "docs/raport").rglob("*.tex"))
]
protocols = [
    str(path.relative_to(ROOT))
    for path in sorted((ROOT / "configs/experiments").rglob("*"))
    if path.suffix in [".yaml", ".json"]
]
payload = {
    "model_revision": "scheduled-start-v2",
    "code_callers": code,
    "reports": reports,
    "scenes": scenes,
    "latex_review": tex,
    "experiment_protocol_review": protocols,
    "note": "Static inventory, not proof of a completed rerun. Indirect engine dispatchers, figures referenced by TeX and frozen worker copies are also covered by the manual dependency report.",
}
assert any(row["path"] == "src/krakbus/calib/context.py" for row in code)
assert any(row["path"].endswith("BusReplayComparisonCity.unity") for row in scenes)
output = ROOT / "docs/benchmarks/scheduled-start-dependencies.json"
output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
