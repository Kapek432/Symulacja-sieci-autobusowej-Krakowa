import zipfile
from datetime import UTC, datetime

import pytest

from krakbus.journeys.gtfs import load_feed


def feed(tmp_path, *, time="31:00:00", flags="0", exception="1", broken=False):
    tables = {
        "agency.txt": "agency_id,agency_name,agency_url,agency_timezone\nx,X,https://example.test,Europe/Warsaw\n",
        "routes.txt": "route_id,route_type\nr,900\n",
        "stops.txt": "stop_id,stop_name,stop_lat,stop_lon,stop_code\na,A,50,20,1-01\nb,A,50.01,20,1-02\n",
        "trips.txt": "route_id,service_id,trip_id\nr,s,t\n",
        "calendar_dates.txt": f"service_id,date,exception_type\ns,20261007,{exception}\n",
        "stop_times.txt": f"trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\nt,{time},{time},a,2,{flags},0\nt,31:10:00,31:10:00,{'missing' if broken else 'b'},10,0,1\n",
    }
    path = tmp_path / "feed.zip"
    with zipfile.ZipFile(path, "w") as z:
        for name, text in tables.items():
            z.writestr(name, text)
    return path


def bounds():
    return datetime(2026, 10, 8, 4, tzinfo=UTC), datetime(2026, 10, 8, 7, tzinfo=UTC)


def test_previous_service_date_31h_numeric_order_flags_and_namespace(tmp_path):
    path = feed(tmp_path, flags="1")
    result = load_feed(path, "T", *bounds())
    (trip,) = result.trips
    assert trip.trip_id == "T:t"
    assert trip.service_date.isoformat() == "2026-10-07"
    assert [s.stop_id for s in trip.stops] == ["T:a", "T:b"]
    assert trip.stops[0].arrival_s == datetime(2026, 10, 8, 5, tzinfo=UTC).timestamp()
    assert not trip.stops[0].pickup
    assert not trip.stops[1].dropoff
    assert load_feed(path, "M", *bounds()).trips[0].trip_id != trip.trip_id
    assert len(result.stops) == 2


def test_removed_service_has_no_trips(tmp_path):
    assert not load_feed(feed(tmp_path, exception="2"), "T", *bounds()).trips


@pytest.mark.parametrize(
    "kwargs", [{"broken": True}, {"time": "31:20:00"}, {"time": "31:99:00"}]
)
def test_invalid_reference_or_chronology_or_clock_is_rejected(tmp_path, kwargs):
    with pytest.raises(ValueError):
        load_feed(feed(tmp_path, **kwargs), "T", *bounds())


def test_week_calendar_with_added_and_removed_dates(tmp_path):
    path = feed(tmp_path)
    with zipfile.ZipFile(path, "a") as z:
        z.writestr(
            "calendar.txt",
            "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\ns,0,0,1,0,0,0,0,20261001,20261031\n",
        )
    assert len(load_feed(path, "T", *bounds()).trips) == 1


def test_dst_service_time_uses_noon_minus_twelve_real_hours(tmp_path):
    path = feed(tmp_path)
    with zipfile.ZipFile(path) as z:
        tables = {name: z.read(name) for name in z.namelist()}
    tables["calendar_dates.txt"] = b"service_id,date,exception_type\ns,20261025,1\n"
    tables["stop_times.txt"] = (
        b"trip_id,arrival_time,departure_time,stop_id,stop_sequence\nt,03:00:00,03:00:00,a,1\nt,03:10:00,03:10:00,b,2\n"
    )
    with zipfile.ZipFile(path, "w") as z:
        for n, raw in tables.items():
            z.writestr(n, raw)
    data = load_feed(
        path,
        "T",
        datetime(2026, 10, 25, tzinfo=UTC),
        datetime(2026, 10, 26, tzinfo=UTC),
    )
    assert (
        data.trips[0].stops[0].arrival_s
        == datetime(2026, 10, 25, 2, tzinfo=UTC).timestamp()
    )


def test_pickup_on_request_and_frequencies_fail_explicitly(tmp_path):
    with pytest.raises(ValueError):
        load_feed(feed(tmp_path, flags="2"), "T", *bounds())
    path = feed(tmp_path)
    with zipfile.ZipFile(path, "a") as z:
        z.writestr(
            "frequencies.txt",
            "trip_id,start_time,end_time,headway_secs\nt,07:00:00,08:00:00,600\n",
        )
    with pytest.raises(ValueError):
        load_feed(path, "T", *bounds())


def test_driver_request_requires_explicit_policy(tmp_path):
    path = feed(tmp_path, flags="3")
    with pytest.raises(ValueError):
        load_feed(path, "T", *bounds())
    imported = load_feed(path, "T", *bounds(), allow_driver_request=True)
    assert imported.trips[0].stops[0].pickup
    assert imported.sources[0]["allow_driver_request"] is True


def test_parent_station_is_preserved_and_minimum_transfer_is_required(tmp_path):
    path = feed(tmp_path)
    with zipfile.ZipFile(path) as z:
        tables = {n: z.read(n) for n in z.namelist()}
    tables["stops.txt"] = (
        b"stop_id,stop_name,stop_lat,stop_lon,parent_station,location_type\np,Station,50,20,,1\na,A,50,20,p,0\nb,B,50.01,20,,0\n"
    )
    tables["transfers.txt"] = b"from_stop_id,to_stop_id,transfer_type\np,b,\n"
    with zipfile.ZipFile(path, "w") as z:
        for n, raw in tables.items():
            z.writestr(n, raw)
    data = load_feed(path, "T", *bounds())
    assert data.stops["T:a"].parent_station == "T:p"
    assert data.transfer_rules[0].kind == 0
    with zipfile.ZipFile(path) as z:
        tables = {n: z.read(n) for n in z.namelist()}
    tables["transfers.txt"] = b"from_stop_id,to_stop_id,transfer_type\np,b,2\n"
    with zipfile.ZipFile(path, "w") as z:
        for n, raw in tables.items():
            z.writestr(n, raw)
    with pytest.raises(ValueError):
        load_feed(path, "T", *bounds())


@pytest.mark.parametrize("issue", ["unknown_service", "bad_exception", "bad_weekday"])
def test_review_calendar_corruption_fails_instead_of_dropping_trips(tmp_path, issue):
    path = feed(tmp_path)
    with zipfile.ZipFile(path) as z:
        tables = {n: z.read(n) for n in z.namelist()}
    if issue == "unknown_service":
        tables["trips.txt"] = tables["trips.txt"].replace(b"r,s,t", b"r,unknown,t")
    elif issue == "bad_exception":
        tables["calendar_dates.txt"] = tables["calendar_dates.txt"].replace(
            b",1\n", b",9\n"
        )
    else:
        tables["calendar.txt"] = (
            b"service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\ns,0,0,9,0,0,0,0,20261001,20261031\n"
        )
    with zipfile.ZipFile(path, "w") as z:
        for name, data in tables.items():
            z.writestr(name, data)
    with pytest.raises(ValueError):
        load_feed(path, "T", *bounds())


def test_read_definitions_does_not_claim_active_service(tmp_path):
    from krakbus.journeys.gtfs import load_stop_definitions

    path = feed(tmp_path)
    definitions = load_stop_definitions(path, "A", {"a"})
    assert set(definitions) == {"A:a"}
    assert definitions["A:a"].stop_id == "A:a"
    with pytest.raises(ValueError):
        load_stop_definitions(path, "A", {"unknown"})
