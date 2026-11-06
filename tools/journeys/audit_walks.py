"""Audyt lokalnego historycznego OSM; nie tworzy pełnego wejścia routingu."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from krakbus.journeys.walk_audit import audit_osm_walks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    # Osobna wersja katalogu chroni wcześniejsze wyniki audytu.
    args.output.mkdir(parents=True, exist_ok=False)
    raw = args.source.read_bytes()
    result = audit_osm_walks(json.loads(raw))
    summary = {
        "schema": "s83-walking-audit-v1",
        "source": str(args.source.resolve()),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "routing_ready": False,
        "eligible_ways": len(result["eligible_way_ids"]),
        "excluded_ways": dict(Counter(v["reason"] for v in result["excluded_ways"])),
        "nodes": len(result["candidate_graph"]["nodes"]),
        "directed_links": len(result["candidate_graph"]["links"]),
        "weak_components": result["components"],
        "review_nodes": len(result["review_nodes"]),
        "missing": [
            "audited stop and point connections",
            "area and roadside walking policy",
            "barrier and entrance review",
            "complete spatial and historical coverage",
        ],
    }
    for name, data in [("audit.json", result), ("summary.json", summary)]:
        (args.output / name).write_text(
            json.dumps(data, ensure_ascii=False, sort_keys=True) + "\n"
        )


if __name__ == "__main__":
    main()
