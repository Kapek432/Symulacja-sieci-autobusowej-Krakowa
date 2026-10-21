"""Bootstrap sparowanych dni, bez pseudoreplikacji zdarzeniami i seedami."""

import numpy as np
import pandas as pd

from krakbus.validation.protocol import Protocol


def summarize_days(metrics: pd.DataFrame, protocol: Protocol) -> pd.DataFrame:
    if metrics.empty:
        return pd.DataFrame()
    rows = []
    rng = np.random.default_rng(protocol.bootstrap_seed)
    groups = ["route_id", "cohort", "model_mode", "metric"]

    def record(frame, values, labels, variant, comparison):
        values = np.asarray(values, dtype=float)
        n = len(values)
        if not n:
            return
        draws = rng.integers(0, n, size=(protocol.bootstrap_resamples, n))
        means = values[draws].mean(axis=1)
        alpha = (1 - protocol.confidence) / 2
        low, high = np.quantile(means, [alpha, 1 - alpha])
        weights = frame.n.to_numpy(float)
        rows.append(
            dict(
                **labels,
                variant=variant,
                comparison=comparison,
                value=float(values.mean()),
                ci_low=float(low),
                ci_high=float(high),
                event_weighted_value=float(np.average(values, weights=weights)),
                n_days=n,
                status="few_days" if n < 5 else "ok",
            )
        )

    for key, group in metrics.groupby(groups, sort=True):
        labels = dict(zip(groups, key))
        if group.duplicated(["service_date", "variant"]).any():
            raise ValueError("wiele wyników metryki na dzień/wariant")
        for variant, part in group.groupby("variant", sort=True):
            finite = part.loc[np.isfinite(part.value)].sort_values("service_date")
            record(finite, finite.value, labels, variant, "absolute")
            for other, baseline in group.groupby("variant", sort=True):
                if variant == other:
                    continue
                paired = finite.merge(
                    baseline[["service_date", "value"]],
                    on="service_date",
                    suffixes=("", "_other"),
                    validate="one_to_one",
                )
                paired = paired.loc[np.isfinite(paired.value_other)]
                record(
                    paired,
                    paired.value - paired.value_other,
                    labels,
                    variant,
                    "minus:" + other,
                )
    return pd.DataFrame(rows)
