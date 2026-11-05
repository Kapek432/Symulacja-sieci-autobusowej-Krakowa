"""Polecenia zamrożenia, porównania i raportu planowych podróży."""

import argparse
import logging
from pathlib import Path

from krakbus.journeys.inputs import freeze_inputs
from krakbus.journeys.report import write_report
from krakbus.journeys.runner import run_comparison


def main(argv: list[str] | None = None) -> None:
    """Uruchamia wybrany krok na jawnych lokalnych wejściach.

    Args:
        argv: Argumenty polecenia; None odczytuje argumenty procesu.

    Raises:
        SystemExit: Błędne argumenty lub dane, z krótkim komunikatem i kodem 2.
    """
    parser = argparse.ArgumentParser(description="Planowe porównanie podróży S83")
    commands = parser.add_subparsers(dest="command", required=True)
    freeze = commands.add_parser("freeze")
    freeze.add_argument("--protocol", type=Path, required=True)
    freeze.add_argument("--output", type=Path, required=True)
    run = commands.add_parser("run")
    run.add_argument("--inputs", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--resume", action="store_true")
    report = commands.add_parser("report")
    report.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        if args.command == "freeze":
            freeze_inputs(args.protocol, args.output)
        elif args.command == "run":
            run_comparison(args.inputs, args.output, args.resume)
        else:
            write_report(args.output)
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))
