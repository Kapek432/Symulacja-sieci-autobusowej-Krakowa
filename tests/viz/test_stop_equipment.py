"""Kontrakt importu inwentaryzacji wyposażenia przystanków."""

import copy
import json

import pytest

from krakbus.viz.stop_equipment import build_stop_equipment, main


def build(settings, probe, digest="a" * 64):
    return build_stop_equipment(settings, probe, digest, max_distance_m=5)


def fixture():
    settings = {
        "stops": [
            {
                "stop_id": "12307",
                "source_stop_code": "826-02",
                "variant": "pole",
                "offset_x": 3,
            }
        ]
    }
    attrs = {
        "OBJECTID": 5440,
        "kod_busman": "826-02",
        "Nazwa_przystanku_nr": "AGH / UR 02",
        "Typ_przystanku": "A",
        "Wiata_liczba": 2,
        "Ławki_poza_wiatą": 0,
        "Ławki_inne_poza_wiatą": 0,
        "Kosze_przystankowe": 2,
        "Kosz_inny": 1,
        "Gablota_rozkładowa": 5,
        "Dodatkowa_gablota": 0,
        "Gablota_na_mapy": 0,
        "Skrzynka_rozkładowa": 0,
        "Nawierzchnia_peronu": "kostka",
        "Pasy_medialne": "tak",
        "Krawężnik_peronowy": "tak",
        "Inne_konstukcje": "zielony przystanek",
        "EditDate": 1767003877013,
    }
    probe = {
        "query_url": "https://example.org/query?outSR=4326",
        "queried_at_utc": "2026-11-04T14:00:00+00:00",
        "stops": [
            {
                "stop_id": "12307",
                "lat": 50.06283,
                "lon": 19.92314,
                "candidates": [
                    {
                        "distance_m": 0.647,
                        "attributes": attrs,
                        "geometry": {"x": 19.923145, "y": 50.062825},
                    }
                ],
            }
        ],
    }
    return settings, probe


def test_import_uses_reviewed_code_and_counts_without_mutating_inputs():
    settings, probe = fixture()
    original = copy.deepcopy((settings, probe))
    result = build(settings, probe)
    stop = result["stops"][0]
    assert stop["variant"] == "shelter"
    assert stop["offset_x"] == 3
    assert stop["equipment"]["shelters"] == 2
    assert stop["equipment"]["bins"] == 3
    assert stop["equipment"]["benches_outside"] == 0
    assert stop["equipment"]["timetable_cases"] == 5
    assert stop["equipment"]["tactile_paving"] == "tak"
    assert stop["equipment"]["notes"] == "zielony przystanek"
    assert result["inventory"]["response_sha256"] == "a" * 64
    assert result["inventory"]["retrieved_at_utc"] == probe["queried_at_utc"]
    assert (settings, probe) == original


def test_unknown_counts_stay_unknown_instead_of_becoming_zero():
    settings, probe = fixture()
    attrs = probe["stops"][0]["candidates"][0]["attributes"]
    attrs["Kosz_inny"] = None
    attrs["Ławki_poza_wiatą"] = None
    attrs["Dodatkowa_gablota"] = None
    result = build(settings, probe)["stops"][0]["equipment"]
    assert (
        result["bins"] == result["benches_outside"] == result["timetable_cases"] == -1
    )


def test_zero_shelters_is_an_explicit_pole_instead_of_unknown():
    settings, probe = fixture()
    probe["stops"][0]["candidates"][0]["attributes"]["Wiata_liczba"] = 0
    result = build(settings, probe)["stops"][0]
    assert result["variant"] == "pole"
    assert result["equipment"]["shelters"] == 0


@pytest.mark.parametrize(
    "fault",
    [
        "code",
        "far",
        "null-shelters",
        "negative",
        "fraction",
        "duplicate-stop",
        "duplicate-code",
        "missing-stop",
        "missing-code",
        "bad-digest",
    ],
)
def test_bad_inventory_is_rejected_before_returning_configuration(fault):
    settings, probe = fixture()
    candidate = probe["stops"][0]["candidates"][0]
    digest = "a" * 64
    if fault == "code":
        candidate["attributes"]["kod_busman"] = "826-01"
    elif fault == "far":
        candidate["distance_m"] = 5.01
    elif fault == "null-shelters":
        candidate["attributes"]["Wiata_liczba"] = None
    elif fault == "negative":
        candidate["attributes"]["Kosze_przystankowe"] = -2
    elif fault == "fraction":
        candidate["attributes"]["Wiata_liczba"] = 1.5
    elif fault == "duplicate-stop":
        probe["stops"].append(copy.deepcopy(probe["stops"][0]))
    elif fault == "duplicate-code":
        probe["stops"][0]["candidates"].append(copy.deepcopy(candidate))
    elif fault == "missing-stop":
        probe["stops"] = []
    elif fault == "missing-code":
        del settings["stops"][0]["source_stop_code"]
    else:
        digest = "not-a-hash"
    with pytest.raises(ValueError):
        build(settings, probe, digest)


def test_cli_rejects_probe_that_disagrees_with_raw_response_without_overwriting(
    tmp_path,
):
    settings, probe = fixture()
    attrs = copy.deepcopy(probe["stops"][0]["candidates"][0]["attributes"])
    attrs["Wiata_liczba"] = 1
    for name, value in (
        ("settings", settings),
        ("probe", probe),
        ("response", {"features": [{"attributes": attrs}]}),
    ):
        (tmp_path / f"{name}.json").write_text(json.dumps(value))
    output = tmp_path / "output.json"
    output.write_text("keep existing configuration")
    with pytest.raises(ValueError, match="surową odpowiedzią"):
        main(
            [
                "--probe",
                str(tmp_path / "probe.json"),
                "--response",
                str(tmp_path / "response.json"),
                "--settings",
                str(tmp_path / "settings.json"),
                "--output",
                str(output),
            ]
        )
    assert output.read_text() == "keep existing configuration"


def test_cli_writes_configuration_and_hash_of_consistent_response(tmp_path):
    import hashlib

    settings, probe = fixture()
    raw = {"features": [copy.deepcopy(probe["stops"][0]["candidates"][0])]}
    for name, value in (("settings", settings), ("probe", probe), ("response", raw)):
        (tmp_path / f"{name}.json").write_text(json.dumps(value))
    output = tmp_path / "output.json"
    main(
        [
            "--probe",
            str(tmp_path / "probe.json"),
            "--response",
            str(tmp_path / "response.json"),
            "--settings",
            str(tmp_path / "settings.json"),
            "--output",
            str(output),
        ]
    )
    result = json.loads(output.read_text())
    assert (
        result["inventory"]["response_sha256"]
        == hashlib.sha256((tmp_path / "response.json").read_bytes()).hexdigest()
    )
    assert result["stops"][0]["equipment"]["shelters"] == 2


def test_two_stops_cannot_reuse_one_source_record():
    settings, probe = fixture()
    settings["stops"].append({**settings["stops"][0], "stop_id": "alias"})
    probe["stops"].append({**copy.deepcopy(probe["stops"][0]), "stop_id": "alias"})
    with pytest.raises(ValueError):
        build(settings, probe)


@pytest.mark.parametrize("fault", ["missing-attribute", "geometry", "distance"])
def test_cli_rejects_partial_or_stale_probe(tmp_path, fault):
    settings, probe = fixture()
    candidate = probe["stops"][0]["candidates"][0]
    raw = {"features": [copy.deepcopy(candidate)]}
    if fault == "missing-attribute":
        del candidate["attributes"]["Kosz_inny"]
    elif fault == "geometry":
        raw["features"][0]["geometry"]["x"] += 0.01
    else:
        probe["stops"][0]["lat"] += 0.01
        candidate["distance_m"] = 0
    for name, value in (("settings", settings), ("probe", probe), ("response", raw)):
        (tmp_path / f"{name}.json").write_text(json.dumps(value))
    output = tmp_path / "output.json"
    output.write_text("keep")
    with pytest.raises(ValueError):
        main(
            [
                "--probe",
                str(tmp_path / "probe.json"),
                "--response",
                str(tmp_path / "response.json"),
                "--settings",
                str(tmp_path / "settings.json"),
                "--output",
                str(output),
            ]
        )
    assert output.read_text() == "keep"
