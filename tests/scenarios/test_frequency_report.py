from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.protocol import FrequencyChange, MetricSettings, Variant
from krakbus.scenarios.uncertainty import summarize_effects
from tests.scenarios.test_inputs import protocol


def test_two_references_and_equal_day_weights(workspace):
    p = replace(
        protocol(workspace),
        days=("2026-10-06", "2026-10-08"),
        replications=3,
        variants=tuple(Variant(v) for v in ("baseline", "reblock_control", "more")),
        references=("baseline", "reblock_control"),
    )
    rows = pd.DataFrame(
        [
            {
                "service_date": d,
                "replication": r,
                "variant": v,
                "route_id": "A",
                "other_route": "",
                "position_bin": -1,
                "metric": "delay_median_s",
                "value": 10 * r
                + (2 if v == "reblock_control" else 7 if v == "more" else 0),
                "unit": "s",
                "n": 10,
                "status": "ok",
            }
            for d in p.days
            for r in range(3)
            for v in ("baseline", "reblock_control", "more")
        ]
    )
    summary = summarize_effects(rows, p)
    part = summary.query("variant == 'more' and reference == 'reblock_control'").iloc[0]
    assert (part.effect, part.ci_low, part.ci_high) == (5, 5, 5)
    assert len(summary) == 4
    rows.loc[(rows.service_date == p.days[0]) & (rows.variant == "more"), "value"] += 10
    assert (
        summarize_effects(rows, p)
        .query("variant == 'more' and reference == 'reblock_control'")
        .iloc[0]
        .effect
        == 10
    )
    rows.loc[(rows.service_date == p.days[0]) & (rows.variant == "more"), "value"] = (
        np.nan
    )
    missing = (
        summarize_effects(rows, p)
        .query("variant == 'more' and reference == 'reblock_control'")
        .iloc[0]
    )
    assert np.isnan(missing.effect) and missing.n_valid_replications == 0


def test_each_variant_scored_on_own_plan():
    from krakbus.scenarios.frequency import prepare_frequency, variant_plan
    from krakbus.scenarios.metrics import score_replication
    from krakbus.sim.run import to_events
    from tests.scenarios.test_frequency import frequency_net

    net = frequency_net()
    target = prepare_frequency(net, FrequencyChange(("A",), "insert"), ("A",))
    ev = to_events(
        target.network,
        np.arange(len(target.network.trips)),
        np.zeros(len(target.plan)),
        "test",
        1,
    ).assign(variant="more", replication=0)
    result = score_replication(ev, target.plan, MetricSettings(min_n=2))
    assert result.query("metric == 'waiting_s'").iloc[0].value > 0
    with pytest.raises(ValueError, match="wsparci"):
        score_replication(ev, variant_plan(net), MetricSettings(min_n=2))
    with pytest.raises(ValueError, match="wsparci"):
        score_replication(ev.iloc[1:], target.plan, MetricSettings(min_n=2))


def test_s3_render_resources(workspace, tmp_path):
    from krakbus.scenarios.report import render_report, write_metrics
    from krakbus.scenarios.runner import run_experiment
    from tests.scenarios.test_frequency_artifacts import frequency_protocol

    p = replace(
        frequency_protocol(workspace), references=("baseline", "reblock_control")
    )
    run = tmp_path / "s3"
    run_experiment(p, workspace[2], run)
    analysis = write_metrics(run, p)
    page = render_report(run, p)
    assert (page.parent / "frequency-headways.png").is_file()
    assert (page.parent / "frequency-blocks.png").is_file()
    assert (page.parent / "resources.csv").is_file()
    assert "minimalnej floty" in page.read_text()
    assert (analysis / "summary.parquet").is_file()


def test_missing_support_preserves_nan():
    from krakbus.scenarios.report import mean_position_curves

    metrics = pd.DataFrame(
        [
            {
                "route_id": "A",
                "variant": "more",
                "position_bin": 0,
                "metric": "sigma_e_position_s",
                "value": 10.0,
                "status": "ok",
            },
            {
                "route_id": "A",
                "variant": "more",
                "position_bin": 0,
                "metric": "sigma_e_position_s",
                "value": np.nan,
                "status": "insufficient_or_constant",
            },
        ]
    )
    result = mean_position_curves(metrics)
    assert np.isnan(result.iloc[0].value)


def test_nonbaseline_single_reference_keeps_label(workspace):
    from tests.scenarios.test_uncertainty import metric_rows

    p = replace(protocol(workspace), replications=3, references=("half",))
    result = summarize_effects(metric_rows(), p)
    assert set(result.reference) == {"half"}
    assert result.query("variant == 'baseline'").iloc[0].effect == -5


def test_single_reference_render_labels(workspace, tmp_path):
    from krakbus.scenarios.report import render_report, write_metrics
    from krakbus.scenarios.runner import run_experiment

    p = replace(protocol(workspace), references=("half",))
    run = tmp_path / "single"
    run_experiment(p, workspace[2], run)
    write_metrics(run, p)
    page = render_report(run, p)
    assert "główne wykresy względem half" in page.read_text()
    assert "Efekt = scenariusz minus baseline." not in page.read_text()
