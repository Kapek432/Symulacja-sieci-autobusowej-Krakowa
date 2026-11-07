"""Testuj potencjalny wpływ odłączonych słupków na graf próbny S83."""

import argparse
import json
from pathlib import Path

import numpy as np
import yaml
from smoke_walk_comparison import ARENA, PLATFORM_EXITS, STUDIO, walking_trial

from krakbus.journeys.codec import read_timetable
from krakbus.journeys.inputs import file_sha
from krakbus.journeys.router import JourneyRouter
from krakbus.journeys.walking import WalkingNetwork, load_limits


class RelaxedWalking:
    """Dopuszcza optymistyczne dojścia wyłącznie jako próbę braków modelu."""

    def __init__(self, network, coordinates, unattached, *, all_walks=False):
        self.network = network
        self.nodes = network.nodes
        self.index = {sid: i for i, sid in enumerate(coordinates)}
        self.ids = list(coordinates)
        self.coordinates = np.radians(list(coordinates.values()))
        self.all_walks = all_walks
        self.unattached = set(unattached)
        self.unattached_indices = np.array(
            [self.index[sid] for sid in sorted(unattached)], dtype=int
        )

    def distances(self, origin, limit):
        result = (
            {origin: 0.0} if self.all_walks else self.network.distances(origin, limit)
        )
        if origin not in self.index:
            return result
        lat, lon = self.coordinates[self.index[origin]]
        indices = (
            np.arange(len(self.ids))
            if origin in self.unattached
            else self.unattached_indices
        )
        targets = self.coordinates[indices]
        dlat = np.sin((targets[:, 0] - lat) / 2) ** 2
        dlon = np.sin((targets[:, 1] - lon) / 2) ** 2
        chord = (
            2 * 6_330_000 * np.sqrt(dlat + np.cos(lat) * np.cos(targets[:, 0]) * dlon)
        )
        # Zapas na niedokładne współrzędne słupków i szacowane dojście Studio.
        # To wyłącznie dolne ograniczenie, nigdy krawędź rzeczywistego grafu.
        allowance = 150 if origin == STUDIO else 75
        if origin != STUDIO:
            chord[indices == self.index[STUDIO]] -= 75
        lengths = np.maximum(0, chord - allowance)
        for i, distance in zip(
            indices[lengths <= limit], lengths[lengths <= limit], strict=True
        ):
            target = self.ids[i]
            result[target] = min(result.get(target, float("inf")), float(distance))
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("audit", "candidates", "offer", "grid", "output"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    parser.add_argument("--all-walks", action="store_true")
    parser.add_argument("--relation")
    parser.add_argument("--bus-anchors", type=Path)
    parser.add_argument("--platform-anchors", type=Path)
    args = parser.parse_args()
    grid = json.loads(args.grid.read_text())
    candidates = json.loads(args.candidates.read_text())
    if (
        grid["audit_sha256"] != file_sha(args.audit)
        or grid["candidates_sha256"] != file_sha(args.candidates)
        or candidates["day"] != grid["day"]
        or list(grid["offer_sha256"].values()) != [file_sha(args.offer)]
    ):
        parser.error("Siatka i wejścia muszą mieć zgodne sumy kontrolne")
    audit = json.loads(args.audit.read_text())
    limits = load_limits()
    for key, path in (
        ("bus_anchors", args.bus_anchors),
        ("platform_anchors", args.platform_anchors),
    ):
        if grid.get(f"{key}_sha256") != (file_sha(path) if path else None):
            parser.error("Niezgodna konfiguracja potwierdzonych przyłączeń")
    bus_anchors = (
        yaml.safe_load(args.bus_anchors.read_text()) if args.bus_anchors else {}
    )
    platform_anchors = (
        yaml.safe_load(args.platform_anchors.read_text())[grid["day"]]
        if args.platform_anchors
        else {}
    )
    nodes, links, attached = walking_trial(
        audit,
        candidates["stops"],
        limits.walking_speed_m_s,
        bus_anchors=bus_anchors,
        platform_anchors=platform_anchors,
    )
    if attached != grid["attachments"] or grid.get("max_offset_m") != 5:
        parser.error("Siatka musi pochodzić z bieżącego grafu o progu 5 m")
    table, _ = read_timetable(args.offer)
    network = WalkingNetwork(nodes | set(table.stops), links)
    coords = {
        sid: (stop.lat, stop.lon)
        for sid, stop in table.stops.items()
        if args.all_walks or sid in candidates["stops"]
    }
    coords.update({sid: tuple(audit["coordinates"][sid]) for sid in (STUDIO, ARENA)})
    unattached = (
        coords.keys()
        - attached.keys()
        - {STUDIO, ARENA, *PLATFORM_EXITS, *platform_anchors}
    )
    relaxed_stops = set(coords) if args.all_walks else unattached
    router = JourneyRouter(
        table, RelaxedWalking(network, coords, relaxed_stops, all_walks=args.all_walks)
    )
    changes = []
    rows = [
        row
        for row in grid["rows"]
        if args.relation is None or row["relation"] == args.relation
    ]
    if not rows:
        parser.error("Brak zapytań dla wskazanej relacji")
    for row in rows:
        old = row["journey"]
        relaxed = router.find(
            row["origin"], row["destination"], old["departure_s"], limits
        )
        if relaxed.status != "found":
            if old["status"] == "found":
                raise ValueError("Poluzowanie dojść usunęło istniejącą trasę")
            continue
        if old["arrival_s"] is not None and relaxed.arrival_s > old["arrival_s"] + 1e-6:
            raise ValueError("Poluzowanie dojść wydłużyło istniejącą trasę")
        if old["arrival_s"] is None or relaxed.arrival_s < old["arrival_s"] - 1:
            used = sorted(
                {
                    sid
                    for leg in relaxed.legs
                    for sid in (leg.from_node, leg.to_node)
                    if sid in unattached
                }
            )
            changes.append(
                {
                    "relation": row["relation"],
                    "origin": row["origin"],
                    "departure_clock_s": row["departure_clock_s"],
                    "unattached": used,
                    "trial_arrival_s": old["arrival_s"],
                    "relaxed_arrival_s": relaxed.arrival_s,
                }
            )
    with args.output.open("x") as stream:
        json.dump(
            {
                "routing_ready": False,
                "grid_sha256": file_sha(args.grid),
                "unattached_count": len(unattached),
                "all_walks": args.all_walks,
                "query_count": len(rows),
                "changes": changes,
            },
            stream,
            indent=2,
        )


if __name__ == "__main__":
    main()
