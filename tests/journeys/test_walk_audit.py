import pytest

from krakbus.journeys.walk_audit import audit_osm_walks


def way(wid, nodes, xy, **tags):
    return {
        "type": "way",
        "id": wid,
        "nodes": nodes,
        "geometry": [{"lat": lat, "lon": lon} for lat, lon in xy],
        "tags": {"highway": "footway", **tags},
    }


def test_crossing_coordinates_do_not_join_different_osm_nodes():
    a = way(1, [1, 2], [(50, 20), (50, 20.001)])
    b = way(2, [3, 4], [(50, 20.001), (50.001, 20.001)])
    result = audit_osm_walks({"elements": [a, b]})
    assert result["components"] == 2
    assert len(result["candidate_graph"]["nodes"]) == 4
    assert result["routing_ready"] is False


def test_permissions_barriers_and_unmodelled_roads_are_reported():
    xy = [(50, 20), (50, 20.001)]
    ways = [
        way(1, [1, 2], xy),
        way(2, [2, 3], xy, foot="no"),
        way(3, [2, 4], xy, access="private"),
        way(4, [2, 5], xy, highway="residential", sidewalk="both"),
        way(5, [2, 6], xy, area="yes"),
    ]
    result = audit_osm_walks({"elements": ways})
    assert result["eligible_way_ids"] == [1]
    assert len(result["excluded_ways"]) == 4
    blocked = audit_osm_walks(
        {
            "elements": [
                ways[0],
                {
                    "type": "node",
                    "id": 2,
                    "lat": 50,
                    "lon": 20.001,
                    "tags": {"barrier": "gate"},
                },
            ]
        }
    )
    assert blocked["candidate_graph"]["links"] == []
    assert blocked["review_nodes"] == [2]


def test_foot_permission_overrides_general_access_and_foot_direction_is_explicit():
    a = way(
        1,
        [1, 2],
        [(50, 20), (50, 20.001)],
        access="private",
        foot="yes",
        **{"oneway:foot": "yes"},
    )
    result = audit_osm_walks({"elements": [a]})
    links = result["candidate_graph"]["links"]
    assert len(links) == 1
    assert links[0]["from_node"] == "osm:1"
    assert links[0]["to_node"] == "osm:2"
    assert 70 < links[0]["distance_m"] < 73


def test_partial_or_inconsistent_geometry_is_an_input_error():
    a = way(1, [1, 2], [(50, 20)])
    with pytest.raises(ValueError):
        audit_osm_walks({"elements": [a]})
    with pytest.raises(ValueError):
        audit_osm_walks({"remark": "timeout", "elements": []})


def test_shared_node_with_inconsistent_coordinates_fails():
    a = way(1, [1, 2], [(50, 20), (50, 20.001)])
    b = way(2, [2, 3], [(51, 21), (51, 21.001)])
    with pytest.raises(ValueError):
        audit_osm_walks({"elements": [a, b]})
