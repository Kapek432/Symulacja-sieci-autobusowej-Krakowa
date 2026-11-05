import pandas as pd
import pytest

from krakbus.journeys.inputs import freeze_inputs
from krakbus.journeys.report import summarize, write_report
from krakbus.journeys.runner import run_comparison
from tests.journeys.test_inputs import protocol


def results():
    rows = []
    for role in ["main", "control"]:
        for i, (base, new) in enumerate(
            [(100, 100.5), (100, 102), (100, None), (None, 90), (None, None)]
        ):
            for variant, total in [
                ("baseline", base),
                ("new_line", new),
                ("strengthening", base),
            ]:
                rows.append(
                    {
                        "query_id": f"{role}-{i}",
                        "day": "2026-10-08",
                        "relation_id": role,
                        "role": role,
                        "variant": variant,
                        "status": "found" if total is not None else "no_connection",
                        "total_s": total,
                        "walk_s": 0 if total is not None else None,
                        "wait_s": 0 if total is not None else None,
                        "ride_s": total,
                        "transfers": 0 if total is not None else None,
                    }
                )
    return pd.DataFrame(rows)


def test_separate_reachability_ties_units_and_relations():
    table = summarize(results())
    assert len(table) == 4
    row = table.loc[table.variant.eq("new_line") & table.role.eq("main")].iloc[0]
    assert (row.n_both, row.n_only_baseline, row.n_only_variant, row.n_neither) == (
        2,
        1,
        1,
        1,
    )
    assert row.share_equal == row.share_slower == 0.5 and row.share_faster == 0
    assert row.median_delta_s == 1.25
    assert row.median_delta_min == pytest.approx(1.25 / 60)


@pytest.mark.parametrize(
    "bad", ["missing_variant_query", "missing_as_zero", "wrong_sum", "duplicate"]
)
def test_invalid_paired_results_are_rejected(bad):
    frame = results()
    if bad == "missing_variant_query":
        frame = frame.iloc[1:]
    elif bad == "missing_as_zero":
        frame.loc[frame.status.eq("no_connection"), "total_s"] = 0
    elif bad == "wrong_sum":
        frame.loc[0, "walk_s"] = 1
    else:
        frame = pd.concat([frame, frame.iloc[:1]])
    with pytest.raises(ValueError):
        summarize(frame)


def test_report_checks_hashes_and_labels_smoke(tmp_path):
    file, _ = protocol(tmp_path)
    freeze = tmp_path / "freeze"
    freeze_inputs(file, freeze)
    output = tmp_path / "run"
    run_comparison(freeze, output)
    write_report(output)
    text = (output / "report.md").read_text()
    assert "smoke" in text and "nie są wynikiem" in text
    assert (output / "summary.csv").exists()
    part = next(output.glob("*.parquet"))
    part.write_bytes(b"bad")
    with pytest.raises(ValueError):
        write_report(output)


def test_report_preserves_component_data_and_rejects_changed_protocol(tmp_path):
    import json

    file, _ = protocol(tmp_path)
    frozen = tmp_path / "freeze"
    freeze_inputs(file, frozen)
    out = tmp_path / "run"
    run_comparison(frozen, out)
    write_report(out)
    assert len(list(out.glob("*.png"))) == 2
    assert len(list(out.glob("*-components.csv"))) == 1
    path = out / "run.json"
    data = json.loads(path.read_text())
    data["protocol"]["limits"]["transfer_buffer_s"] = 90
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        write_report(out)


def test_explicit_frozen_equality_tolerance():
    table = summarize(results(), equal_time_tolerance_s=3)
    row = table.loc[table.variant.eq("new_line") & table.role.eq("main")].iloc[0]
    assert row.share_equal == 1 and row.share_slower == 0
