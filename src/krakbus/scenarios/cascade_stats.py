"""Skrzyżowany bootstrap źródeł/tła i opisowy geometryczny ogon kaskad."""

import numpy as np
import pandas as pd


def geometric_tail(
    size, capacity, limited, *, minimum=5, min_cases=50, min_sources=20, source_ids=None
):
    """Porównuje ogon skończonych kaskad z ograniczonym modelem wykładniczym.

    Args:
        size: Nieujemne całkowite rozmiary kaskad w skończonym grafie.
        capacity: Dodatnia pojemność ścieżki każdego przypadku, co najmniej size.
        limited: Czy efekt pozostaje nad progiem na końcu ścieżki; wtedy size=H.
        minimum: Ustalony wcześniej próg ogona s_min.
        min_cases: Minimalna liczba przypadków ogona.
        min_sources: Minimalna liczba różnych źródeł (data,trip_id) w ogonie.
        source_ids: Identyfikator źródła każdego przypadku, współdzielony między
            replikacjami; None traktuje każdy przypadek jako osobne źródło.

    Returns:
        Status, n_tail/n_sources/n_ended, parametr q geometrycznego ogona,
        udział ograniczonych historią i opisowa odległość CCDF od modelu.
        Brak wsparcia, brak naturalnych zakończeń lub zerowa nadwyżka daje NaN q.

    Raises:
        ValueError: Nieskończone, niecałkowite lub niespójne rozmiary/cenzura.
    """
    size = np.asarray(size, float)
    capacity = np.asarray(capacity, float)
    limited = np.asarray(limited, bool)
    if (
        size.ndim != 1
        or size.shape != capacity.shape
        or size.shape != limited.shape
        or not np.isfinite(size).all()
        or not np.isfinite(capacity).all()
        or np.any(size < 0)
        or np.any(capacity < 1)
        or np.any(size > capacity)
        or np.any(size != np.floor(size))
        or np.any(capacity != np.floor(capacity))
        or np.any(limited & (size != capacity))
    ):
        raise ValueError("niepoprawne rozmiary lub ograniczenie kaskad")
    source_ids = np.arange(len(size)) if source_ids is None else np.asarray(source_ids)
    if source_ids.shape != size.shape:
        raise ValueError("niezgodne źródła ogona")
    tail = size >= minimum
    n = int(tail.sum())
    sources = len(set(source_ids[tail]))
    ended = int((tail & ~limited).sum())
    excess = float((size[tail] - minimum).sum())
    row = {
        "n_tail": n,
        "n_sources": sources,
        "n_ended": ended,
        "limited_fraction": float(limited[tail].mean()) if n else np.nan,
        "q": np.nan,
        "ccdf_distance": np.nan,
    }
    if n < min_cases or sources < min_sources:
        return row | {"status": "insufficient_support"}
    if ended == 0 or excess <= 0:
        return row | {"status": "unidentified_tail"}
    q = excess / (excess + ended)
    grid = np.arange(minimum, int(capacity[tail].max()) + 1)
    empirical = np.array([(size[tail] >= k).mean() for k in grid])
    predicted = np.array(
        [(capacity[tail] >= k).mean() * q ** (k - minimum) for k in grid]
    )
    return row | {
        "status": "descriptive_fit",
        "q": q,
        "ccdf_distance": float(abs(empirical - predicted).max()),
    }


def summarize_cascades(samples, settings, days):
    """Raportuje rozkłady i CI z zachowaniem parowania źródeł oraz tła.

    Args:
        samples: Długa tabela scope/service_date/source_index/replication/factor,
            threshold_s, size/lines/capacity/boundary_limited.
        settings: Rozwiązane ustawienia źródeł, replikacji, bootstrapu i ogona;
            sources_used i replications_used określają rzeczywiście wykonany etap.
        days: Wszystkie zamrożone dni, w stałej kolejności i z równą wagą.

    Returns:
        Słownik tabel summary, paired, tails oraz ccdf. N<30 ma wyłącznie
        wartości opisowe i NaN CI. P90/mediana nie mają CI. Źródła losujemy
        osobno w dniach/panelach, wspólne replikacje i parowanie m zachowujemy.

    Raises:
        ValueError: Brakujące kombinacje, duplikaty lub niefinitywne rozmiary.
    """
    d, s, r = len(days), settings["sources_used"], settings["replications_used"]
    factors = settings["factors"]
    b = settings["bootstrap_resamples"]
    if samples.duplicated(
        [
            "scope",
            "service_date",
            "source_index",
            "replication",
            "factor",
            "threshold_s",
        ]
    ).any():
        raise ValueError("duplikat kaskady")
    expected = pd.MultiIndex.from_product(
        [days, range(s), range(r)],
        names=["service_date", "source_index", "replication"],
    )
    rng = np.random.default_rng(settings["bootstrap_seed"])
    rep_w = rng.multinomial(r, np.full(r, 1 / r), size=b) if r >= 30 else None
    alpha = (1 - settings["confidence"]) / 2
    summary, paired, tails, ccdf = [], [], [], []
    for scope, scope_rows in samples.groupby("scope", sort=True):
        source_w = (
            rng.multinomial(s, np.full(s, 1 / s), size=(b, d)) if r >= 30 else None
        )

        def bootstrap(array, source_w=source_w):
            tmp = np.einsum("bds,dsrm->brm", source_w, array, optimize=True)
            return np.einsum("br,brm->bm", rep_w, tmp, optimize=True) / (d * s * r)

        for threshold, part in scope_rows.groupby("threshold_s", sort=True):
            arrays = {}
            for column in ["size", "lines", "capacity", "boundary_limited"]:
                frame = part.pivot(
                    index=["service_date", "source_index", "replication"],
                    columns="factor",
                    values=column,
                )
                if set(frame.index) != set(expected) or set(frame.columns) != set(
                    factors
                ):
                    raise ValueError("niekompletne źródła lub replikacje kaskad")
                array = frame.reindex(index=expected, columns=factors).to_numpy(float)
                if not np.isfinite(array).all():
                    raise ValueError("nieskończone kaskady")
                arrays[column] = array.reshape(d, s, r, len(factors))
            sizes = arrays["size"]
            limited = arrays["boundary_limited"]
            values = {
                "mean_size": sizes,
                "p_zero": (sizes == 0).astype(float),
                "p_ge2": (sizes >= 2).astype(float),
                "p_ge10": (sizes >= 10).astype(float),
                "mean_lines": arrays["lines"],
                "p_multiline": (arrays["lines"] >= 2).astype(float),
                "p_boundary_limited": limited,
            }
            for metric, array in values.items():
                point = array.mean(axis=(0, 1, 2))
                boot = bootstrap(array) if r >= 30 else None
                for i, m in enumerate(factors):
                    low, high = (
                        np.quantile(boot[:, i], [alpha, 1 - alpha])
                        if boot is not None
                        else (np.nan, np.nan)
                    )
                    summary.append(
                        {
                            "scope": scope,
                            "threshold_s": threshold,
                            "factor": m,
                            "metric": metric,
                            "value": point[i],
                            "ci_low": low,
                            "ci_high": high,
                            "n_sources_per_day": s,
                            "n_replications": r,
                            "n_days": d,
                        }
                    )
                    if m != 1:
                        ref = factors.index(1.0)
                        diff = boot[:, i] - boot[:, ref] if boot is not None else None
                        a, z = (
                            np.quantile(diff, [alpha, 1 - alpha])
                            if diff is not None
                            else (np.nan, np.nan)
                        )
                        paired.append(
                            {
                                "scope": scope,
                                "threshold_s": threshold,
                                "factor": m,
                                "reference_factor": 1.0,
                                "metric": metric,
                                "effect": point[i] - point[ref],
                                "ci_low": a,
                                "ci_high": z,
                            }
                        )
            tail = sizes >= settings["tail_min_size"]
            excess = np.where(tail, sizes - settings["tail_min_size"], 0.0)
            ended = (tail & ~limited.astype(bool)).astype(float)
            if r >= 30:
                boot_excess = bootstrap(excess)
                boot_ended = bootstrap(ended)
            for i, m in enumerate(factors):
                flat = sizes[:, :, :, i].ravel()
                cap = arrays["capacity"][:, :, :, i].ravel()
                lim = limited[:, :, :, i].ravel().astype(bool)
                source_ids = np.repeat(np.arange(d * s), r)
                fit = geometric_tail(
                    flat,
                    cap,
                    lim,
                    minimum=settings["tail_min_size"],
                    min_cases=settings["tail_min_cases"],
                    min_sources=settings["tail_min_sources"],
                    source_ids=source_ids,
                )
                qlow, qhigh, valid = np.nan, np.nan, np.nan
                if fit["status"] == "descriptive_fit" and r >= 30:
                    good = (boot_ended[:, i] > 0) & (boot_excess[:, i] > 0)
                    valid = float(good.mean())
                    if valid >= settings["tail_bootstrap_valid_fraction"]:
                        qs = boot_excess[good, i] / (
                            boot_excess[good, i] + boot_ended[good, i]
                        )
                        qlow, qhigh = np.quantile(qs, [alpha, 1 - alpha])
                tails.append(
                    {
                        "scope": scope,
                        "threshold_s": threshold,
                        "factor": m,
                        **fit,
                        "q_ci_low": qlow,
                        "q_ci_high": qhigh,
                        "bootstrap_valid_fraction": valid,
                    }
                )
                for metric, value in [
                    ("median_size", np.median(flat)),
                    ("p90_size", np.quantile(flat, 0.9)),
                ]:
                    summary.append(
                        {
                            "scope": scope,
                            "threshold_s": threshold,
                            "factor": m,
                            "metric": metric,
                            "value": value,
                            "ci_low": np.nan,
                            "ci_high": np.nan,
                            "n_sources_per_day": s,
                            "n_replications": r,
                            "n_days": d,
                        }
                    )
                tail_mask = flat >= settings["tail_min_size"]
                tail_mass = tail_mask.mean()
                for k in range(1, int(cap.max()) + 1):
                    predicted = (
                        tail_mass
                        * (cap[tail_mask] >= k).mean()
                        * fit["q"] ** (k - settings["tail_min_size"])
                        if fit["status"] == "descriptive_fit"
                        and k >= settings["tail_min_size"]
                        else np.nan
                    )
                    ccdf.append(
                        {
                            "scope": scope,
                            "threshold_s": threshold,
                            "factor": m,
                            "size": k,
                            "probability": float((flat >= k).mean()),
                            "geometric_capacity_reference": predicted,
                        }
                    )
    return {
        "summary": pd.DataFrame(summary),
        "paired": pd.DataFrame(paired),
        "tails": pd.DataFrame(tails),
        "ccdf": pd.DataFrame(ccdf),
    }
