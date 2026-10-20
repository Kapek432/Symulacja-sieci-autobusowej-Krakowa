import pandas as pd
from matplotlib.figure import Figure

from krakbus.validation.report import _profile_plots


def test_headway_error_profile_label_matches_quantity(tmp_path, monkeypatch):
    labels = []
    save = Figure.savefig

    def capture(figure, *args, **kwargs):
        labels.extend(ax.get_ylabel() for ax in figure.axes)
        return save(figure, *args, **kwargs)

    monkeypatch.setattr(Figure, "savefig", capture)
    frame = pd.DataFrame(
        {
            "cohort": ["valid"],
            "route_id": ["179"],
            "service_date": ["2026-10-14"],
            "variant": ["m3"],
            "source": ["observed"],
            "position_bin": [0],
            "sigma_e_s": [15.0],
        }
    )
    _profile_plots(frame, "position_bin", tmp_path)
    assert labels == ["σ błędu odstępu [s]"]
