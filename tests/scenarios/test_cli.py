from krakbus.scenarios.cli import main


def test_cli_exposes_stages():
    import pytest

    with pytest.raises(SystemExit) as error:
        main(["--help"])
    assert error.value.code == 0
