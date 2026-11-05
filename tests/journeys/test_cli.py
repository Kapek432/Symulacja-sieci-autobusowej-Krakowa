import pytest

from krakbus.journeys.cli import main
from tests.journeys.test_inputs import protocol


def test_cli_smoke_pipeline_and_missing_inputs(tmp_path):
    file, _ = protocol(tmp_path)
    frozen = tmp_path / "frozen"
    out = tmp_path / "out"
    main(["freeze", "--protocol", str(file), "--output", str(frozen)])
    main(["run", "--inputs", str(frozen), "--output", str(out)])
    main(["report", "--output", str(out)])
    assert (out / "report.md").is_file()
    with pytest.raises(SystemExit) as error:
        main(
            [
                "run",
                "--inputs",
                str(tmp_path / "absent"),
                "--output",
                str(tmp_path / "bad"),
            ]
        )
    assert error.value.code == 2
