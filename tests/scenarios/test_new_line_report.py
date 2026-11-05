"""Raport zachowuje braki oferty i ograniczenia modeli przeniesionych."""

import json

import pandas as pd
import pytest

from krakbus.scenarios.new_line_report import render_new_line_report
from tests.scenarios.test_new_line_runner import (
    invoke,
    small,  # noqa: F401
)


@pytest.fixture
def report_case(small):  # noqa: F811 - pytest rozwiązuje zaimportowaną fixturę po nazwie.
    return invoke(small, "smoke")


def test_report_preserves_empty_od_and_budget_mismatch(report_case):
    paths = render_new_line_report(report_case)
    summary = pd.read_csv(paths["summary"])
    assert summary.query("metric == 'W_s'").delta.isna().all()
    assert "budget_matched" in pd.read_parquet(
        report_case / "partitions/plans/resources.parquet"
    )
    assert "smoke" in paths["report"].read_text()


def test_report_marks_transferred_models_and_conditional_context(report_case):
    report = render_new_line_report(report_case)["report"].read_text()
    assert "parametry przeniesione" in report and "gamma=0" in report
    assert "popytu" in report and "NaN" in report


def test_figures_have_no_issue_numbers_and_sources_have_run_sha(report_case):
    paths = render_new_line_report(report_case)
    sources = json.loads(paths["sources"].read_text())
    assert sources["run_sha256"] and sources["titles"]
    assert all("#" not in title for title in sources["titles"])
    assert paths["figure"].is_file()


def test_report_exports_absolute_offer_and_route_summaries(report_case):
    paths = render_new_line_report(report_case)
    absolute = pd.read_csv(paths["absolute"])
    routes = pd.read_csv(paths["routes"])
    assert {"W_s", "CV", "n_departures", "coverage_s"} <= set(absolute.columns)
    assert {"mean_delay_s", "mean_trip_duration_s"} <= set(routes.columns)
    assert paths["waiting_figure"].is_file()
