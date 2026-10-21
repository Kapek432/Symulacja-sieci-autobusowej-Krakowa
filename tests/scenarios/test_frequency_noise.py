from dataclasses import replace

import numpy as np
import pytest

from krakbus.scenarios.frequency import change_timetable
from krakbus.scenarios.protocol import FrequencyChange
from krakbus.sim.noise import draw_noise
from krakbus.sim.params import EtaParams, LoopParams
from tests.scenarios.test_frequency import frequency_net
from tests.sim.conftest import zero_model


def model():
    return zero_model(
        eta=EtaParams(df=4, scale_s=30),
        loop=LoopParams(l_min_s=60, delta_mean_s=5, delta_sd_s=20),
    )


@pytest.mark.parametrize("mode", ["insert", "thin"])
def test_existing_noise_survives_insert_delete_reorder(mode):
    from krakbus.scenarios.frequency_noise import remap_frequency_noise

    net = frequency_net()
    target, _ = change_timetable(net, FrequencyChange(("A",), mode))
    noise = draw_noise(net, model(), 99)
    mapped = remap_frequency_noise(net, target, noise, model(), 99)
    for tid in set(net.trips.index) & set(target.trips.index):
        assert (
            mapped.delta[target.trips.index.get_loc(tid)]
            == noise.delta[net.trips.index.get_loc(tid)]
        )
        np.testing.assert_array_equal(
            mapped.eta[target.stop_times.trip_id.eq(tid)],
            noise.eta[net.stop_times.trip_id.eq(tid)],
        )
    np.testing.assert_array_equal(noise.u, mapped.u)
    assert noise.e_d == mapped.e_d


def test_new_trip_noise_is_independent_and_repeatable():
    from krakbus.scenarios.frequency_noise import remap_frequency_noise

    net = frequency_net()
    target, lineage = change_timetable(net, FrequencyChange(("A",), "insert"))
    noise = draw_noise(net, model(), 99)
    mapped = remap_frequency_noise(net, target, noise, model(), 99)
    again = remap_frequency_noise(net, target, noise, model(), 99)
    np.testing.assert_array_equal(mapped.eta, again.eta)
    for row in lineage.query("action == 'inserted'").itertuples():
        assert not np.array_equal(
            mapped.eta[target.stop_times.trip_id.eq(row.trip_id)],
            noise.eta[net.stop_times.trip_id.eq(row.source_trip_id)],
        )


def test_identity_noise_and_events():
    from krakbus.scenarios.frequency_noise import remap_frequency_noise
    from krakbus.sim.fast import run_fast

    net = frequency_net()
    noise = draw_noise(net, model(), 99)
    mapped = remap_frequency_noise(net, net, noise, model(), 99)
    np.testing.assert_array_equal(mapped.delta, noise.delta)
    selected = np.arange(len(net.trips))
    np.testing.assert_array_equal(
        run_fast(net, selected, noise, model(), {}),
        run_fast(net, selected, mapped, model(), {}),
    )


def test_service_seconds_and_horizon():
    from krakbus.scenarios.frequency_noise import remap_frequency_noise

    net = frequency_net()
    late = replace(
        net,
        stop_times=net.stop_times.assign(
            dep_s=net.stop_times.dep_s + 86400, arr_s=net.stop_times.arr_s + 86400
        ),
    )
    noise = draw_noise(late, model(), 99)
    remap_frequency_noise(late, late, noise, model(), 99)
    bad = replace(
        late, stop_times=late.stop_times.assign(dep_s=late.stop_times.dep_s + 1000)
    )
    with pytest.raises(ValueError, match="horyzont"):
        remap_frequency_noise(late, bad, noise, model(), 99)
