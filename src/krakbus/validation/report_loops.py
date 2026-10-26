"""Krzywe pochłaniania: stałe przedziały i równa waga dni."""

import matplotlib.pyplot as plt
import pandas as pd


def loop_curves(frame):
    """Agreguje pochłanianie opóźnień po przedziałach rezerwy najpierw w dniach.

    Args:
        frame: Tabela par pętli z opóźnieniami i rezerwą w sekundach oraz etykietami
            wariantu i dnia.

    Returns:
        Krzywe z `absorption_s`, `n_days` i `n_pairs`; pusta ramka przy braku par.
    """
    if frame.empty:
        return pd.DataFrame()
    frame = frame.copy()
    frame["end_delay_bin_s"] = (frame.end_delay_s // 300 * 300).astype(int)
    frame["reserve_bin_s"] = (frame.reserve_s // 600 * 600).astype(int)
    labels = [
        "cohort",
        "route_id",
        "variant",
        "source",
        "end_delay_bin_s",
        "reserve_bin_s",
    ]
    replicas = frame.groupby(labels + ["service_date", "replication"]).absorption_s.agg(
        absorption_s="mean", n="size"
    )
    # Najpierw uśredniamy seedy, potem dni z równą wagą; liczba replikacji nie zwiększa n_pairs.
    daily = replicas.groupby(labels + ["service_date"]).agg(
        absorption_s=("absorption_s", "mean"), n=("n", "max")
    )
    return (
        daily.groupby(labels)
        .agg(
            absorption_s=("absorption_s", "mean"),
            n_days=("absorption_s", "size"),
            n_pairs=("n", "sum"),
        )
        .reset_index()
    )


def render_loops(curves, root, prefix):
    """Zapisuje wykresy pochłaniania opóźnień na pętlach.

    Args:
        curves: Krzywe średniego pochłaniania opóźnienia według przedziałów rezerwy.
        root: Katalog główny źródeł lub plików wynikowych.
        prefix: Prefiks nazwy zapisywanych wykresów.

    Returns:
        Lista względnych ścieżek zapisanych wykresów PNG; pusta, gdy brak krzywych.
    """
    paths = []
    if curves.empty:
        return paths
    for (cohort, route), group in curves.groupby(["cohort", "route_id"]):
        fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
        # Obserwacje są skopiowane pod wariantami, więc rysujemy je tylko raz dla danej rezerwy.
        seen = set()
        for (variant, source, reserve), part in group.groupby(
            ["variant", "source", "reserve_bin_s"]
        ):
            if source == "observed" and reserve in seen:
                continue
            if source == "observed":
                seen.add(reserve)
            eligible = part.loc[part.n_pairs.ge(10)]
            if eligible.empty:
                continue
            ax.plot(
                eligible.end_delay_bin_s + 150,
                eligible.absorption_s,
                marker=".",
                label=f"{'obs' if source == 'observed' else variant}, zapas {reserve}–{reserve + 600} s",
            )
        ax.plot(
            [0, 1200],
            [0, 1200],
            color="grey",
            linestyle=":",
            label="pełne pochłonięcie",
        )
        ax.set_title(
            f"{cohort}, linia {route}: średnie dni, pary na rzeczywistym wsparciu"
        )
        ax.set_xlabel("Opóźnienie na końcu kursu [s], przedziały 300 s")
        ax.set_ylabel("Pochłonięte opóźnienie [s]")
        ax.grid(alpha=0.2)
        handles, _ = ax.get_legend_handles_labels()
        if handles:
            ax.legend(fontsize=6, ncol=2)
        name = f"figures/{prefix}-{cohort}-{route}-loops.png"
        (root / "figures").mkdir(exist_ok=True)
        fig.savefig(root / name, dpi=150)
        plt.close(fig)
        paths.append(name)
    return paths
