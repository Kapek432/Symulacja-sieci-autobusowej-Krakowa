"""Komenda run-scenarios: audyt, przebiegi, metryki i raport M5."""

import argparse
import logging
from pathlib import Path

from krakbus.config import DEFAULT_CONFIG
from krakbus.scenarios.inputs import load_scenario_inputs
from krakbus.scenarios.protocol import load_protocol
from krakbus.scenarios.runner import run_experiment


def main(argv=None):
    """Obsługuje etapy audytu, symulacji, metryk i raportu scenariuszy.

    Args:
        argv: Argumenty wiersza poleceń bez nazwy programu albo None dla sys.argv.

    Raises:
        ValueError: Niepoprawny protokół, wejścia, stan wznowienia lub dane analizy.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--stage", choices=["audit", "run", "metrics", "report", "all"], default="all"
    )
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    p = load_protocol(args.scenario, args.config)
    if args.stage == "audit":
        inputs = load_scenario_inputs(p, args.config)
        logging.getLogger(__name__).info(
            "audyt OK: %s dni, modele %s", len(p.days), inputs.origins
        )
    elif args.stage == "run":
        run_experiment(p, args.config, args.output, resume=args.resume)
    else:
        if args.stage == "all":
            run_experiment(p, args.config, args.output, resume=args.resume)
        from krakbus.scenarios.report import render_report, write_metrics

        if args.stage in {"metrics", "all"}:
            write_metrics(args.output, p)
        if args.stage in {"report", "all"}:
            render_report(args.output, p)


if __name__ == "__main__":
    main()
