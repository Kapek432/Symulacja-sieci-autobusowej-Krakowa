import json

import pandas as pd
import pytest

from krakbus.calib.fit import apply_parameters, fit_study, parameter_values
from krakbus.calib.objective import FrozenObjective
from krakbus.sim.params import load_sim_config


def test_parameter_application_preserves_global_context():
    config = load_sim_config()
    params = parameter_values(config)
    params["eta.scale_s"] = 25.0
    params["drift.poza"] = -3.0
    fitted = apply_parameters(config, params)
    assert fitted.model.eta.scale_s == 25
    assert fitted.model.drift_s_per_min["poza"] == -3
    assert fitted.model.u == config.model.u
    assert fitted.model.day_effect_sd_s == config.model.day_effect_sd_s
    assert config.model.drift_s_per_min["poza"] == 3


class ToyContext:
    sim_config = load_sim_config()

    def evaluate(self, config, seeds):
        assert seeds == [1, 2]
        return pd.DataFrame(
            {"value": [config.model.eta.scale_s]}, index=["segment/179/poza/q0.5"]
        )


def settings():
    baseline = parameter_values(load_sim_config())
    return {
        "seeds": [1, 2],
        "sampler_seed": 4,
        "startup_trials": 2,
        "bounds": {k: {"low": v - 1, "high": v + 1} for k, v in baseline.items()},
    }


def test_checkpoint_resume_and_contract_mismatch(tmp_path):
    context = ToyContext()
    objective = FrozenObjective(
        pd.DataFrame(
            {"value": [0.0], "scale": [1.0], "weight": [1.0]},
            index=["segment/179/poza/q0.5"],
        )
    )
    out = tmp_path / "fit"
    fit_study(context, objective, settings(), {"route": "179"}, out, 3, resume=False)
    saved = json.loads((out / "result.json").read_text())
    assert saved["n_trials"] == 3
    assert saved["best_value"] <= saved["baseline_value"]
    with pytest.raises(ValueError, match="resume"):
        fit_study(
            context, objective, settings(), {"route": "179"}, out, 4, resume=False
        )
    fit_study(context, objective, settings(), {"route": "179"}, out, 5, resume=True)
    assert json.loads((out / "result.json").read_text())["n_trials"] == 5
    with pytest.raises(ValueError, match="kontrakt"):
        fit_study(context, objective, settings(), {"route": "169"}, out, 6, resume=True)


def test_continuous_and_resumed_search_match(tmp_path):
    objective = FrozenObjective(
        pd.DataFrame(
            {"value": [0.0], "scale": [1.0], "weight": [1.0]},
            index=["segment/179/poza/q0.5"],
        )
    )
    for path, budgets in [(tmp_path / "one", [5]), (tmp_path / "two", [3, 5])]:
        for i, budget in enumerate(budgets):
            fit_study(
                ToyContext(),
                objective,
                settings(),
                {"route": "179"},
                path,
                budget,
                resume=i > 0,
            )
    a = pd.read_parquet(tmp_path / "one/trials.parquet")
    b = pd.read_parquet(tmp_path / "two/trials.parquet")
    assert a.params.tolist() == b.params.tolist()
    assert a.value.tolist() == b.value.tolist()


def test_resume_marks_interrupted_trial_failed_and_invalid_candidate_is_persisted(
    tmp_path,
):
    import optuna
    from optuna.trial import TrialState

    class InvalidContext(ToyContext):
        def evaluate(self, config, seeds):
            if config.model.eta.scale_s != self.sim_config.model.eta.scale_s:
                raise ValueError("missing active feature")
            return super().evaluate(config, seeds)

    objective = FrozenObjective(
        pd.DataFrame(
            {"value": [0.0], "scale": [1.0], "weight": [1.0]},
            index=["segment/179/poza/q0.5"],
        )
    )
    path = tmp_path / "study"
    fit_study(InvalidContext(), objective, settings(), {}, path, 2, resume=False)
    study = optuna.load_study(
        storage=f"sqlite:///{path / 'study.sqlite3'}", study_name="pilot"
    )
    assert study.trials[1].state == TrialState.FAIL
    study.ask()  # proces przerwany między ask i tell
    fit_study(InvalidContext(), objective, settings(), {}, path, 3, resume=True)
    study = optuna.load_study(
        storage=f"sqlite:///{path / 'study.sqlite3'}", study_name="pilot"
    )
    assert study.trials[2].state == TrialState.FAIL
    assert study.best_trial.number == 0


def test_interrupted_baseline_does_not_publish_partial_experiment(tmp_path):
    class InterruptedContext(ToyContext):
        def evaluate(self, config, seeds):
            raise RuntimeError("interrupted baseline")

    objective = FrozenObjective(
        pd.DataFrame(
            {"value": [0.0], "scale": [1.0], "weight": [1.0]},
            index=["segment/179/poza/q0.5"],
        )
    )
    out = tmp_path / "fit"
    with pytest.raises(RuntimeError):
        fit_study(InterruptedContext(), objective, settings(), {}, out, 1, resume=False)
    assert not out.exists()
    fit_study(ToyContext(), objective, settings(), {}, out, 1, resume=False)
    assert (out / "prepared/snapshot.json").exists()


def test_sampler_streams_do_not_overlap_between_master_seeds():
    from krakbus.calib.fit import sampler_trial_seed

    assert sampler_trial_seed(517, 1) == sampler_trial_seed(517, 1)
    assert sampler_trial_seed(517, 1) != sampler_trial_seed(518, 0)
    seeds = [
        sampler_trial_seed(master, trial)
        for master in [517, 518, 519]
        for trial in range(64)
    ]
    assert len(set(seeds)) == len(seeds)


RETRY_FREE = [
    "drift.poza",
    "drift.szczyt_rano",
    "drift.szczyt_pop",
    "eta.scale_s",
    "loop.l_min_s",
]


def test_retry_space_frees_only_listed_parameters():
    from krakbus.calib.fit import RetrySpace, RouteSpace

    config = load_sim_config()
    space = RetrySpace("A", RETRY_FREE)
    assert space.stage == "route-retry"
    assert list(space.values(config)) == RETRY_FREE
    out = space.apply(config, {**space.values(config), "eta.scale_s": 33.0})
    full = RouteSpace("A").values(out)
    assert full["eta.scale_s"] == 33.0
    assert full["eta.df"] == RouteSpace("A").values(config)["eta.df"]
    with pytest.raises(ValueError):
        RetrySpace("A", ["eta.nieznany"]).values(config)
    with pytest.raises(ValueError):
        space.apply(config, {**space.values(config), "eta.df": 3.0})
