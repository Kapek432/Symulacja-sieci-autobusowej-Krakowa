import pytest

from krakbus.viz.city.cli import main


def test_invalid_stage_does_not_start_export(monkeypatch):
    monkeypatch.setattr("sys.argv", ["export-city", "--stage", "wrong"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
