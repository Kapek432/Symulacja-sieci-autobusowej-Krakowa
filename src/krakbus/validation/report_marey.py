"""Marey z zarchiwizowanych sieci; pierwszy dzień i seed każdej kohorty."""

import pandas as pd

from krakbus.calib.summary import KEY
from krakbus.sim.network import Network
from krakbus.viz.marey import marey_figure


def render_marey(audit, predictions, stops, root):
    """Zapisuje wykresy Mareya porównujące plan, obserwacje i predykcje.

    Args:
        audit: Katalog audytu z planem, obserwacjami, początkami dni i zarchiwizowanymi
            sieciami.
        predictions: Predykcje zdarzeń z kluczem przystankowym oraz `variant`, `cohort`,
            `model_mode` i `replication`; opóźnienia w sekundach.
        stops: Tabela przystanków z identyfikatorami i współrzędnymi.
        root: Katalog główny źródeł lub plików wynikowych.

    Returns:
        Lista względnych ścieżek PNG dla pierwszego dnia i seeda każdej kohorty.
    """
    plan = pd.read_parquet(audit / "plan.parquet")
    observed = pd.read_parquet(audit / "observed.parquet")
    starts = (
        pd.read_parquet(audit / "day-starts.parquet")
        .set_index("service_date")
        .day_start
    )
    paths = []
    for cohort, group in predictions.groupby("cohort"):
        day, seed = min(group.service_date), min(group.replication)
        pred = group.loc[group.service_date.eq(day) & group.replication.eq(seed)]
        obs = observed.loc[observed.service_date.eq(day)]
        netroot = audit / "network" / day
        net = Network(
            day,
            float(starts.loc[day]),
            pd.read_parquet(netroot / "trips.parquet").set_index("trip_id"),
            pd.read_parquet(netroot / "stop_times.parquet"),
            pd.read_parquet(netroot / "segments.parquet").set_index("seg_id"),
        )
        obs = (
            obs.merge(plan[KEY + ["arr_s"]], on=KEY, suffixes=("", "_plan"))
            if "arr_s" not in obs
            else obs.copy()
        )
        obs["arr_ts"] = net.day_start + obs.arr_s + obs.arr_delay_s
        for route in sorted(pred.route_id.astype(str).unique()):
            figure = marey_figure(net, stops, route, {"obs": obs, "sim": pred})
            name = f"figures/marey-{cohort}-{day}-{route}-s{seed}.png"
            (root / "figures").mkdir(exist_ok=True)
            figure.savefig(root / name, dpi=120)
            figure.clear()
            paths.append(name)
    return paths
