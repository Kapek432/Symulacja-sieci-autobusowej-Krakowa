import hashlib
import json
import zipfile
from pathlib import Path

import pandas as pd
import pytest
import yaml
from test_headway_coverage import DAY, START, events, reports

from krakbus.observed import coverage_audit
from krakbus.observed.coverage_audit import choose_days, read_reports, run_audit


def test_choose_days_is_strict_and_defaults_to_complete_weekdays():
    registry = pd.DataFrame(
        [
            ("2026-10-08", "complete"),
            ("2026-10-09", "gap"),
            ("2026-10-10", "complete"),
            ("2026-10-11", "special"),
        ],
        columns=["service_date", "status"],
    )
    assert choose_days(registry) == ["2026-10-08"]
    for days in [["2026-10-09"], ["2026-10-10"], ["2026-10-20"], []]:
        with pytest.raises(ValueError):
            choose_days(registry, days)
    with pytest.raises(ValueError):
        choose_days(registry.iloc[:0])


def make_inputs(tmp_path):
    raw, processed = tmp_path / "raw", tmp_path / "processed"
    (raw / "static").mkdir(parents=True)
    vp = raw / "vehicle_positions" / f"date={DAY}"
    vp.mkdir(parents=True)
    r = reports().assign(fetched_at=lambda d: d.veh_ts + 5)
    r.to_parquet(vp / "part-070000.parquet", index=False)
    r.iloc[:2].to_parquet(vp / "part-071000.parquet", index=False)
    (processed / "events").mkdir(parents=True)
    e = events()
    e.to_parquet(processed / "events" / f"{DAY}.parquet", index=False)
    pd.DataFrame([{"service_date": DAY, "status": "complete", "role": "valid"}]).to_csv(
        processed / "days.csv", index=False
    )
    (processed / "manifest.json").write_text('{"days": {}}')
    with zipfile.ZipFile(raw / "static" / "GTFS_KRK_A_20261008_000000.zip", "w") as z:
        z.writestr(
            "trips.txt",
            "trip_id,route_id,direction_id,service_id,block_id\n"
            "a,179,0,svc,ba\nb,179,0,svc,bb\nc,179,0,svc,bc\n",
        )
        z.writestr(
            "stop_times.txt",
            "trip_id,stop_sequence,stop_id,arrival_time,departure_time\n"
            + "".join(
                f"{trip},{seq},{stop},{hhmm}:00,{hhmm}:00\n"
                for trip, times in [
                    ("a", ["06:59", "07:00", "07:01"]),
                    ("b", ["07:09", "07:10", "07:11"]),
                    ("c", ["07:19", "07:20", "07:21"]),
                ]
                for seq, stop, hhmm in zip(
                    [10, 30, 70], ["first", "mid", "last"], times
                )
            ),
        )
        z.writestr("stops.txt", "stop_id,stop_name,stop_lat,stop_lon\nmid,Mid,50,19\n")
        z.writestr(
            "calendar_dates.txt", "service_id,date,exception_type\nsvc,20261008,1\n"
        )
    config = yaml.safe_load(Path("configs/config.yaml").read_text())
    config["data"].update(raw_dir=str(raw), processed_dir=str(processed))
    config["headway_coverage"] = {
        "start_s": 18000,
        "end_s": 82800,
        "window_s": 7200,
        "headway_bins_s": [0, 300, 600, 900, 86400],
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(config))
    return path, raw, processed


def test_read_reports_deduplicates_across_files_and_checks_window(tmp_path):
    _, raw, _ = make_inputs(tmp_path)
    paths = sorted((raw / "vehicle_positions").glob("date=*/*.parquet"))
    frame, counts = read_reports(paths, START + 18000, START + 82800)
    assert len(frame) == 3
    assert counts["duplicate_reports"] == 3
    assert counts["input_rows"] == 6
    assert set(frame.current_status) == {0, 1, 2}


def test_audit_writes_real_outputs_and_exact_input_manifest(tmp_path):
    config, raw, processed = make_inputs(tmp_path)
    output = tmp_path / "audit"
    result = run_audit(config, output)
    assert result["days"] == [DAY]
    assert result["summary"]["n_pairs"] == 2
    assert result["summary"]["n_observed_pairs"] == 2
    assert result["summary"]["n_reports"] == 3
    assert result["summary"]["n_status1"] == 1
    assert result["summary"]["n_observed_gaps"] == 2
    assert result["summary"]["n_gaps_skipping_visits"] == 0
    assert result["summary"]["pair_coverage"] == 1
    assert pd.read_parquet(output / "visits.parquet").shape[0] == 3
    assert pd.read_csv(output / "by_day.csv").iloc[0].n_visits == 3
    assert pd.read_csv(output / "by_actual_headway.csv").n_visits.sum() == 2
    for name in [
        "coverage_by_headway.png",
        "observed_gaps.png",
        "dwell_by_headway.png",
    ]:
        assert (output / name).stat().st_size > 1000
    manifest = json.loads((output / "manifest.json").read_text())
    expected = [
        config,
        processed / "days.csv",
        processed / "manifest.json",
        processed / "events" / f"{DAY}.parquet",
        *sorted(raw.rglob("*.parquet")),
        *sorted((raw / "static").glob("*.zip")),
    ]
    for path in expected:
        assert (
            manifest["input_sha256"][str(path)]
            == hashlib.sha256(path.read_bytes()).hexdigest()
        )
    for name, digest in manifest["output_sha256"].items():
        assert hashlib.sha256((output / name).read_bytes()).hexdigest() == digest
    assert manifest["code_sha256"]


def test_audit_rejects_missing_files_empty_route_and_existing_output(tmp_path):
    config, _raw, processed = make_inputs(tmp_path)
    with pytest.raises(ValueError, match="linii"):
        run_audit(config, tmp_path / "no_route", routes=["999"])
    assert not (tmp_path / "no_route" / "manifest.json").exists()
    out = tmp_path / "exists"
    out.mkdir()
    (out / "important.txt").write_text("preserve")
    with pytest.raises(FileExistsError):
        run_audit(config, out)
    assert (out / "important.txt").read_text() == "preserve"
    event_path = processed / "events" / f"{DAY}.parquet"
    event_path.rename(event_path.with_suffix(".saved"))
    with pytest.raises(FileNotFoundError):
        run_audit(config, tmp_path / "missing_event")


def test_no_raw_files_or_no_matching_observations_is_explicit(tmp_path):
    config, raw, processed = make_inputs(tmp_path)
    e = events().iloc[:0]
    e.to_parquet(processed / "events" / f"{DAY}.parquet", index=False)
    result = run_audit(config, tmp_path / "empty_observations")
    assert result["summary"]["n_good_arrivals"] == 0
    assert result["summary"]["n_observed_gaps"] == 0
    assert result["summary"]["pair_coverage"] == 0
    assert result["summary"]["median_dwell_s"] is None
    for path in (raw / "vehicle_positions").rglob("*.parquet"):
        path.rename(path.with_suffix(".saved"))
    with pytest.raises(FileNotFoundError, match="raport"):
        run_audit(config, tmp_path / "missing_raw")


def test_code_change_during_run_prevents_publication(tmp_path, monkeypatch):
    config, _, _ = make_inputs(tmp_path)
    original = coverage_audit.sha256
    calls = []

    def changing_source(path):
        if path.name == "headway_coverage.py":
            calls.append(path)
            if len(calls) > 1:
                return "0" * 64
        return original(path)

    monkeypatch.setattr(coverage_audit, "sha256", changing_source)
    with pytest.raises(ValueError, match="kod.*zmieni"):
        run_audit(config, tmp_path / "changed_code")
    assert not (tmp_path / "changed_code").exists()


@pytest.mark.parametrize("field", ["arr_s", "dep_s", "stop_id"])
def test_audit_rejects_events_from_incompatible_schedule(tmp_path, field):
    config, _, processed = make_inputs(tmp_path)
    event_path = processed / "events" / f"{DAY}.parquet"
    observations = pd.read_parquet(event_path)
    middle_bus = observations.trip_id.eq("b")
    if field == "stop_id":
        observations.loc[middle_bus, field] = "former-stop"
    else:
        observations.loc[middle_bus, field] -= 300
        delay = field.replace("_s", "_delay_s")
        observations.loc[middle_bus, delay] += 300
    observations.to_parquet(event_path, index=False)

    output = tmp_path / "different_schedule"
    with pytest.raises(ValueError, match="GTFS.*(czas rozkładowy|metadane)"):
        run_audit(config, output, routes=["179"])
    assert not output.exists()
