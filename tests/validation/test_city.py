from dataclasses import replace

import pandas as pd

from krakbus.validation.artifacts import open_run
from krakbus.validation.city import run_city
from krakbus.validation.inputs import load_inputs
from krakbus.validation.protocol import load_protocol


def test_city_writes_complete_day_replications_and_smoke(workspace, tmp_path):
    snapshot, registry, config = workspace
    p = replace(
        load_protocol(config),
        routes=("A", "B"),
        variants=("m3", "no_cross_route_blocks"),
    )
    inputs = load_inputs(snapshot, registry, p)
    output = tmp_path / "run"
    open_run(output, {}, resume=False)
    run_city(inputs, p, output)
    folders = list((output / "partitions").glob("city-*/events.parquet"))
    assert len(folders) == 4
    assert all(len(pd.read_parquet(p)) == 18 for p in folders)
    assert (output / "partitions/blocks/diagnostics.parquet").is_file()
    # No block-only pairs in this network; don't invent a zero correlation.
    assert pd.read_parquet(output / "partitions/blocks/summary.parquet").empty
