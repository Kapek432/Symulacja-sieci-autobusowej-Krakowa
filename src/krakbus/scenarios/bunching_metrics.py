"""Stałe kohorty odstępów, miary zbijania i sparowana niepewność Monte Carlo."""

import numpy as np
import pandas as pd


def headway_cohort(net, routes, settings):
    """Wybiera grupy przyjazdów wyłącznie według rozkładu.

    Args:
        net: Sieć dnia z wierszami stop_times i metadanymi kursów.
        routes: Linie panelu, identyfikatory tekstowe.
        settings: window_s [s], bin_s [s], min_events.

    Returns:
        Ramka indeksowana pozycją w stop_times, z group, h0_s, planowym arr_s,
        trip_id, block_key i linią/kierunkiem/przystankiem. h0_s to mediana
        dodatnich planowych odstępów grupy; końce kursów są wykluczone.

    Raises:
        ValueError: Brak kwalifikowanych grup.
    """
    tr, st = net.trips, net.stop_times
    frame = st.copy()
    for col in ["route_id", "direction_id", "block_key"]:
        frame[col] = frame.trip_id.map(tr[col])
    first = frame.groupby("trip_id", sort=False).cumcount()
    last = frame.groupby("trip_id", sort=False).cumcount(ascending=False)
    start, end = settings["window_s"]
    frame = frame.loc[
        frame.route_id.astype(str).isin(routes)
        & first.gt(0)
        & last.gt(0)
        & frame.arr_s.ge(start)
        & frame.arr_s.lt(end)
    ].copy()
    frame["time_bin"] = ((frame.arr_s - start) // settings["bin_s"]).astype(int)
    keys = ["route_id", "direction_id", "stop_id", "time_bin"]
    parts = []
    for _, group in frame.groupby(keys, sort=True):
        gaps = np.diff(np.sort(group.arr_s.to_numpy(float)))
        if (
            len(group) < settings["min_events"]
            or group.trip_id.duplicated().any()
            or not (gaps > 0).any()
        ):
            continue
        parts.append(group.assign(group=len(parts), h0_s=np.median(gaps[gaps > 0])))
    if not parts:
        raise ValueError("brak kwalifikowanych grup odstępów")
    return pd.concat(parts)


def measure_bunching(cohort, clocks, settings):
    """Liczy miary rzeczywistych sąsiadów w zamrożonych grupach.

    Args:
        cohort: Ramka headway_cohort z group, block_key, arr_s i h0_s.
        clocks: Zegary przyjazdu [s doby GTFS] w pełnej kolejności stop_times.
        settings: window_s [s] i bunching_fraction jako część h0.

    Returns:
        Para słownika metryk i tabeli per grupa. Miary: cv_h (średnia ważona
        parami), close_fraction, mean_headway_s, first_found i restricted_first_s.
        Brak par lub zerowa średnia odstępu jest błędem, a nie pominiętą grupą.

    Raises:
        ValueError: Brak skończonych zegarów, par albo dodatniej średniej.
    """
    frame = cohort.assign(actual_s=np.asarray(clocks)[cohort.index])
    if not np.isfinite(frame.actual_s).all():
        raise ValueError("brak zegarów kohorty")
    start, end = settings["window_s"]
    codes, labels = pd.factorize(frame.group, sort=True)
    times = frame.actual_s.to_numpy(float)
    blocks = frame.block_key.to_numpy()
    reference = frame.h0_s.to_numpy(float)
    # Sortowanie raz dla całego panelu zamiast osobnej ramki dla każdej grupy.
    order = np.lexsort((frame.trip_id.astype(str).to_numpy(), times, codes))
    g, times, blocks, h0 = codes[order], times[order], blocks[order], reference[order]
    eligible = (g[1:] == g[:-1]) & (blocks[1:] != blocks[:-1])
    which = g[1:][eligible]
    gaps = np.diff(times)[eligible]
    following = times[1:][eligible]
    close = gaps < settings["bunching_fraction"] * h0[1:][eligible]
    count = np.bincount(which, minlength=len(labels))
    sums = np.bincount(which, weights=gaps, minlength=len(labels))
    if np.any(count == 0) or np.any(sums <= 0):
        raise ValueError("brak dodatniej średniej odstępów")
    mean = sums / count
    second = np.bincount(which, weights=gaps * gaps, minlength=len(labels)) / count
    # Zabezpieczenie wyłącznie przed ujemnym zaokrągleniem wariancji.
    variance = np.maximum(0.0, second - mean * mean)
    close_count = np.bincount(which, weights=close.astype(float), minlength=len(labels))
    group_h0 = frame.groupby("group", sort=True).h0_s.first().to_numpy(float)
    groups = pd.DataFrame(
        {
            "group": labels,
            "n_pairs": count,
            "n_close": close_count.astype(int),
            "cv_h": np.sqrt(variance) / mean,
            "mean_headway_s": mean,
            "h0_s": group_h0,
        }
    )
    first_times = following[close & (following >= start) & (following < end)]
    found = bool(len(first_times))
    first = float(first_times.min() - start) if found else end - start
    return {
        "cv_h": float(np.average(groups.cv_h, weights=count)),
        "close_fraction": float(close_count.sum() / count.sum()),
        "mean_headway_s": float(sums.sum() / count.sum()),
        "first_found": float(found),
        "restricted_first_s": first,
        "outside_window_fraction": float(
            ((frame.actual_s < start) | (frame.actual_s >= end)).mean()
        ),
        "n_pairs": int(count.sum()),
        "n_groups": len(groups),
    }, groups


def summarize_bunching(samples, identity):
    """Agreguje dni i sparowane replikacje bez pseudoreplikacji par.

    Args:
        samples: Metryki panel/scope/service_date/replication/gamma, bez duplikatów.
        identity: Tożsamość runnera z dniami, ustawieniami i liczebnością etapu.

    Returns:
        Tabele poziomów summary i różnic względem gamma=0 paired; 95% CI
        z całych replikacji wspólnych dla dni i wariantów. N<30 nie ma CI.

    Raises:
        ValueError: Brak lub duplikat komórki albo niefinitywna metryka.
    """
    cfg = identity["settings"]
    days, reps, gammas = identity["days"], identity["replications_used"], cfg["gammas"]
    index = pd.MultiIndex.from_product(
        [days, range(reps)], names=["service_date", "replication"]
    )
    rng = np.random.default_rng(cfg["bootstrap_seed"])
    weights = (
        rng.multinomial(reps, np.full(reps, 1 / reps), size=cfg["bootstrap_resamples"])
        / reps
        if reps >= 30
        else None
    )
    alpha = (1 - cfg["confidence"]) / 2
    summary, paired = [], []
    keys = ["panel", "scope", "service_date", "replication", "gamma"]
    if samples.duplicated(keys).any():
        raise ValueError("duplikaty metryk zbijania")
    expected_panels = {"corridor", "dense"}
    actual = set(zip(samples.panel, samples.scope))
    if actual != {(p, s) for p in expected_panels for s in cfg["scopes"]}:
        raise ValueError("brak panelu lub zakresu")
    metrics = [
        "cv_h",
        "close_fraction",
        "mean_headway_s",
        "first_found",
        "restricted_first_s",
        "outside_window_fraction",
        "rejected",
    ]
    for (panel, scope), part in samples.groupby(["panel", "scope"], sort=True):
        for metric in metrics:
            wide = part.pivot(
                index=["service_date", "replication"], columns="gamma", values=metric
            )
            if set(wide.index) != set(index) or set(wide.columns) != set(gammas):
                raise ValueError("niekompletna siatka zbijania")
            values = wide.reindex(index=index, columns=gammas).to_numpy(float)
            # Brakująca komórka nie jest tym samym co jawnie nieważny przebieg.
            if len(part) != len(index) * len(gammas):
                raise ValueError("niekompletna siatka zbijania")
            missing = ~np.isfinite(values)
            rejected = (
                part.pivot(
                    index=["service_date", "replication"],
                    columns="gamma",
                    values="rejected",
                )
                .reindex(index=index, columns=gammas)
                .to_numpy(float)
            )
            if not np.isfinite(rejected).all() or not np.isin(rejected, [0, 1]).all():
                raise ValueError("niepoprawny status przebiegu")
            if np.any(missing & (rejected != 1)) or (
                metric == "rejected" and missing.any()
            ):
                raise ValueError("nieskończone miary poprawnej realizacji")
            by_rep = values.reshape(len(days), reps, len(gammas)).mean(axis=0)
            point = by_rep.mean(axis=0)
            boot = weights @ by_rep if weights is not None else None
            ref = gammas.index(0.0)
            for i, gamma in enumerate(gammas):
                lo, hi = (
                    np.quantile(boot[:, i], [alpha, 1 - alpha])
                    if boot is not None
                    else (np.nan, np.nan)
                )
                labels = {
                    "panel": panel,
                    "scope": scope,
                    "gamma": gamma,
                    "metric": metric,
                }
                summary.append(
                    labels
                    | {
                        "status": "outside_model_domain"
                        if metric != "rejected" and rejected[:, i].any()
                        else "complete",
                        "value": point[i],
                        "ci_low": lo,
                        "ci_high": hi,
                        "n_days": len(days),
                        "n_replications": reps,
                    }
                )
                if gamma:
                    lo, hi = (
                        np.quantile(boot[:, i] - boot[:, ref], [alpha, 1 - alpha])
                        if boot is not None
                        else (np.nan, np.nan)
                    )
                    paired.append(
                        labels
                        | {"effect": point[i] - point[ref], "ci_low": lo, "ci_high": hi}
                    )
    return {"summary": pd.DataFrame(summary), "paired": pd.DataFrame(paired)}
