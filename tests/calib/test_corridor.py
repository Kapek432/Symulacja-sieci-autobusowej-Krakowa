import pandas as pd

from krakbus.calib.corridor import CorridorSpace
from krakbus.calib.fit import fit_study
from krakbus.calib.objective import FrozenObjective
from krakbus.sim.params import load_sim_config


def test_corridor_parameters_are_local_and_u_is_shared():
    cfg = load_sim_config()
    space = CorridorSpace(("179", "169"))
    values = space.values(cfg)
    values["route.179.drift.poza"] = -5.0
    values["route.169.eta.scale_s"] = 30.0
    values["u.sigma_s"] = 12.0
    values["u.rho"] = 0.8
    values["day_effect_sd_s"] = 2.0
    fitted = space.apply(cfg, values)
    assert fitted.model.routes["179"].drift_s_per_min["poza"] == -5
    assert (
        fitted.model.routes["169"].drift_s_per_min["poza"]
        == cfg.model.drift_s_per_min["poza"]
    )
    assert fitted.model.routes["169"].eta.scale_s == 30
    assert fitted.model.routes["179"].eta.scale_s == cfg.model.eta.scale_s
    assert fitted.model.u.sigma_s == 12
    assert fitted.model.day_effect_sd_s == 2
    assert fitted.model.gamma == 0
    assert not cfg.model.routes
    assert space.values(fitted) == values


def test_corridor_runner_reuses_checkpoint_and_exports_route_models(tmp_path):
    cfg = load_sim_config()
    space = CorridorSpace(("179", "169"))

    class Context:
        sim_config = cfg

        def evaluate(self, config, seeds):
            return pd.DataFrame(
                {"value": [config.model.u.sigma_s]}, index=["u/169/179/correlation"]
            )

    objective = FrozenObjective(
        pd.DataFrame(
            {"value": [0.0], "scale": [1.0], "weight": [1.0]},
            index=["u/169/179/correlation"],
        )
    )
    settings = {
        "seeds": [1],
        "sampler_seed": 2,
        "startup_trials": 2,
        "bounds": {
            k: {"low": v - 0.5, "high": v + 0.5} for k, v in space.values(cfg).items()
        },
    }
    path = tmp_path / "corridor"
    fit_study(
        Context(),
        objective,
        settings,
        {"stage": space.stage},
        path,
        2,
        resume=False,
        space=space,
    )
    fit_study(
        Context(),
        objective,
        settings,
        {"stage": space.stage},
        path,
        3,
        resume=True,
        space=space,
    )
    fitted = load_sim_config(path / "best.yaml")
    assert set(fitted.model.routes) == {"179", "169"}
    assert fitted.model.u.sigma_s <= cfg.model.u.sigma_s


def test_corridor_cli_freezes_then_resumes_and_exports_provisional_layers(
    tmp_path, monkeypatch
):
    import yaml

    from krakbus.calib.context import CalibrationContext
    from krakbus.calib.corridor import main
    from krakbus.config import DEFAULT_CONFIG
    from krakbus.sim.params import DEFAULT_SIM_CONFIG

    cfg = load_sim_config()

    class Context:
        sim_config = cfg

        @property
        def networks(self):
            return {"2026-10-05": None, "2026-10-06": None}

        support = None

        def evaluate(self, config, seeds):
            return pd.DataFrame(
                {"value": [config.model.u.sigma_s]}, index=["u/169/179/correlation"]
            )

    objective = FrozenObjective(
        pd.DataFrame(
            {"value": [0.0], "scale": [1.0], "weight": [1.0]},
            index=["u/169/179/correlation"],
        )
    )
    monkeypatch.setattr(CalibrationContext, "load", lambda *a, **k: Context())
    monkeypatch.setattr(
        "krakbus.calib.objective.freeze_objective", lambda *a, **k: objective
    )
    config = yaml.safe_load(DEFAULT_CONFIG.read_text())
    config["calibration"]["corridor"]["routes"] = ["179", "169"]
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(config))
    snapshot = tmp_path / "input"
    snapshot.mkdir()
    (snapshot / "snapshot.json").write_text("{}")
    output = tmp_path / "run"
    argv = [
        "--snapshot",
        str(snapshot),
        "--output",
        str(output),
        "--config",
        str(path),
        "--warm-start",
        f"179={DEFAULT_SIM_CONFIG}",
    ]
    main(argv + ["--trials", "2"])
    main(argv + ["--trials", "3", "--resume"])
    layer = yaml.safe_load((output / "layers/global.yaml").read_text())
    assert layer["status"] == "provisional"
    assert (output / "layers/routes/179.yaml").exists()
    assert (output / "layers/routes/169.yaml").exists()


def test_local_fit_updates_selected_override_and_preserves_other_routes():
    from krakbus.calib.fit import RouteSpace
    from krakbus.sim.params import local_params

    cfg = load_sim_config()
    corridor = CorridorSpace(("179", "169"))
    cfg = corridor.apply(cfg, corridor.values(cfg))
    space = RouteSpace("179")
    values = space.values(cfg)
    values["drift.poza"] = -11.0
    values["eta.scale_s"] = 25.0
    fitted = space.apply(cfg, values)
    assert local_params(fitted.model, "179").drift_s_per_min["poza"] == -11
    assert local_params(fitted.model, "179").eta.scale_s == 25
    assert fitted.model.routes["169"] == cfg.model.routes["169"]
    assert fitted.model.u == cfg.model.u
    assert fitted.model.drift_s_per_min == cfg.model.drift_s_per_min
