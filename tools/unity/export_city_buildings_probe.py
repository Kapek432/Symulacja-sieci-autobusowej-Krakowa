"""Diagnostic export: skip disjoint NMT grids; retain the normal exporter CLI.

Run from the repository root with uv run python tools/unity/export_city_buildings_probe.py
and the same arguments as export-buildings. This does not patch production sources.
"""

import math
import time

import numpy as np

from krakbus.viz.buildings_ground import BuildingGround
from krakbus.viz.export_buildings import main

original = BuildingGround.minimum
checks = 0
started = time.perf_counter()


def minimum(self, polygon):
    global checks
    if not hasattr(self, "_spike_rects"):
        self._spike_rects = np.asarray([g.rect for g in self.grids])
    a, b, c, d = polygon.bounds
    r = self._spike_rects
    indices = np.flatnonzero(
        (r[:, 0] < c) & (r[:, 2] > a) & (r[:, 1] < d) & (r[:, 3] > b)
    )
    result = math.inf
    for i in indices:
        value = self.grids[i].minimum(polygon)
        if value is None:
            result = None
            break
        result = min(result, value)
    if result is not None and not math.isfinite(result):
        result = None
    checks += 1
    if checks <= 30 or checks % 10000 == 0:
        expected = original(self, polygon)
        assert result == expected, (checks, result, expected)
        print(
            f"checked={checks}, elapsed_s={time.perf_counter() - started:.1f}, candidates={len(indices)}",
            flush=True,
        )
    return result


if __name__ == "__main__":
    BuildingGround.minimum = minimum
    main()
    print(
        f"Done; compared original minimum at first 30 and every 10000th building; calls={checks}",
        flush=True,
    )
