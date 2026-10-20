import json

import pandas as pd
import pytest

from krakbus.calib.snapshot import verify_snapshot
from krakbus.validation.artifacts import open_run, write_partition
from krakbus.validation.report import render_report


def complete_run(tmp_path, *, with_oot=False):
    run = tmp_path / "run"
    open_run(
        run,
        {
            "protocol": {
                "cohorts": [
                    ["valid", ["2026-10-14"]],
                    ["out_of_time", ["2026-10-15"] if with_oot else []],
                ],
                "seeds": [1],
            }
        },
        resume=False,
    )
    write_partition(
        run,
        "audit",
        {
            "cohorts.parquet": pd.DataFrame(
                {
                    "cohort": ["valid", "out_of_time"],
                    "status": ["available", "available" if with_oot else "unavailable"],
                }
            )
        },
    )
    summary = pd.DataFrame(
        {
            "cohort": ["valid", "out_of_time"],
            "route_id": ["179"] * 2,
            "variant": ["m3"] * 2,
            "comparison": ["absolute"] * 2,
            "metric": ["rmse_s"] * 2,
            "value": [10.0, 100.0],
            "ci_low": [9.0, 90.0],
            "ci_high": [11.0, 110.0],
            "n_days": [1, 1],
        }
    )
    if not with_oot:
        summary = summary.loc[summary.cohort.eq("valid")]
    write_partition(run, "compare", {"summary.parquet": summary})
    return run


def test_report_refuses_incomplete_run(tmp_path):
    run = tmp_path / "run"
    open_run(run, {}, resume=False)
    with pytest.raises(ValueError, match="niekomplet"):
        render_report(run, tmp_path / "report")


def test_report_refuses_missing_requested_conditional_partition(tmp_path):
    run = complete_run(tmp_path)
    manifest = json.loads((run / "run.json").read_text())
    manifest["identity"]["protocol"]["variants"] = ["m3", "m3_known_day"]
    (run / "run.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="warunkow"):
        render_report(run, tmp_path / "report")


def test_cohorts_never_averaged_together(tmp_path):
    output = render_report(complete_run(tmp_path, with_oot=True), tmp_path / "report")
    data = pd.read_csv(output / "compare/summary.csv")
    assert data.set_index("cohort").value.to_dict() == {
        "valid": 10.0,
        "out_of_time": 100.0,
    }
    verify_snapshot(output)


def test_empty_cohort_is_unavailable(tmp_path):
    output = render_report(complete_run(tmp_path), tmp_path / "report")
    data = pd.read_csv(output / "cohorts.csv")
    assert data.set_index("cohort").loc["out_of_time", "status"] == "unavailable"


def test_report_links_relative_artifacts(tmp_path):
    output = render_report(complete_run(tmp_path), tmp_path / "report")
    html = (output / "index.html").read_text()
    assert 'href="compare/summary.csv"' in html
    assert str(tmp_path) not in html
    source = json.loads((output / "run.json").read_text())
    assert source["identity"]["protocol"]["seeds"] == [1]
