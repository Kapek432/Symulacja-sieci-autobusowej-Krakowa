import json

from krakbus.validation.latex_export import export_latex
from krakbus.validation.report import render_report
from tests.validation.test_report import complete_run


def test_latex_numbers_come_from_verified_report(tmp_path):
    report = render_report(complete_run(tmp_path), tmp_path / "report")
    output = export_latex(report, tmp_path / "generated")
    assert "10,00" in (output / "results.tex").read_text()
    manifest = json.loads((output / "sources.json").read_text())
    assert manifest["report_sha256"]
