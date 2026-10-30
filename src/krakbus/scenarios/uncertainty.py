"""Bootstrap całych sparowanych replikacji, warunkowy na dniach i modelu."""

import numpy as np
import pandas as pd

GROUPS = ["route_id", "other_route", "position_bin", "metric", "unit"]


def summarize_effects(metrics, protocol):
    """Agreguje sparowane efekty i bootstrapuje całe replikacje.

    Każdy dzień ma równą wagę. Przedział opisuje niepewność Monte Carlo przy
    ustalonym modelu i dniach, bez niepewności kalibracji ani doboru dni.
    Brak miary w którymkolwiek dniu uniemożliwia wyznaczenie pełnego efektu.

    Args:
        metrics: Długa tabela miar, kompletna po dniach, replikacjach i wariantach
            wewnątrz każdej grupy GROUPS; value jest wyrażone w unit.
        protocol: Referencje, warianty, liczba replikacji i ustawienia bootstrapu.

    Returns:
        Tabela średnich value, efektów wariant minus referencja, ci_low, ci_high,
        liczebności i statusu. Przedziały zachowują jednostkę miary.

    Raises:
        ValueError: Duplikaty kluczy lub niekompletny iloczyn dni, replikacji i
            wariantów.
    """
    groups = GROUPS + (["scope_id"] if "scope_id" in metrics else [])
    keys = groups + ["service_date", "replication", "variant"]
    if metrics.duplicated(keys).any():
        raise ValueError("duplikat sparowanej replikacji")
    expected = pd.MultiIndex.from_product(
        [
            protocol.days,
            range(protocol.replications),
            [v.name for v in protocol.variants],
        ],
        names=["service_date", "replication", "variant"],
    )
    rows = []
    alpha = (1 - protocol.confidence) / 2
    rng = np.random.default_rng(protocol.bootstrap_seed)
    # Same bootstrap indices for all metrics, days and variants.
    draws = rng.integers(
        0, protocol.replications, (protocol.bootstrap_resamples, protocol.replications)
    )
    for key, group in metrics.groupby(groups, sort=True, dropna=False):
        indexed = group.set_index(
            ["service_date", "replication", "variant"]
        ).sort_index()
        if set(indexed.index) != set(expected):
            raise ValueError("niekompletne sparowane replikacje/dni/warianty")
        values = indexed.value.unstack("variant")
        for reference in protocol.references:
            baseline = values[reference]
            for variant in [v.name for v in protocol.variants]:
                if protocol.references != ("baseline",) and variant == reference:
                    continue
                difference = values[variant] - baseline
                # Missing days are never silently reweighted to the available days.
                effects = (
                    difference.groupby("replication")
                    .agg(lambda s: s.mean() if s.notna().all() else np.nan)
                    .reindex(range(protocol.replications))
                )
                absolute = (
                    values[variant]
                    .groupby("replication")
                    .agg(lambda s: s.mean() if s.notna().all() else np.nan)
                )
                ok = np.isfinite(effects).all()
                if ok:
                    # Resamplujemy replikacje po uśrednieniu stałego zestawu dni,
                    # zachowując parowanie wariantów; nie jest to bootstrap dni ani modelu.
                    low, high = np.quantile(
                        effects.to_numpy()[draws].mean(axis=1), [alpha, 1 - alpha]
                    )
                else:
                    low, high = np.nan, np.nan
                rows.append(
                    dict(zip(groups, key))
                    | {
                        **(
                            {"reference": reference}
                            if protocol.references != ("baseline",)
                            else {}
                        ),
                        "variant": variant,
                        "value": float(absolute.mean())
                        if absolute.notna().all()
                        else np.nan,
                        "effect": float(effects.mean()) if ok else np.nan,
                        "ci_low": float(low),
                        "ci_high": float(high),
                        "n_replications": protocol.replications,
                        "n_valid_replications": int(effects.notna().sum()),
                        "n_days": len(protocol.days),
                        "n": int(group.loc[group.variant.eq(variant), "n"].sum()),
                        "status": "ok" if ok else "undefined_metric",
                        "uncertainty": "Monte Carlo conditional on fixed model and days",
                    }
                )
    return pd.DataFrame(rows)
