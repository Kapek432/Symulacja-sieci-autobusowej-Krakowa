import pytest

from krakbus.scenarios.cascade_report import report_cascades
from krakbus.validation.artifacts import open_run


@pytest.mark.parametrize("mode", ["audit", "smoke"])
def test_report_refuses_audit_or_missing_panels(tmp_path, mode):
    output = tmp_path / "report"
    open_run(
        output,
        {
            "revision": "M5-34-single-source-v1",
            "mode": mode,
            "settings": {},
            "days": [],
        },
        resume=False,
    )
    with pytest.raises(ValueError):
        report_cascades(output)
