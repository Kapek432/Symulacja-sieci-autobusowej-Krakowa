"""Publiczna bramka pojedynczej kalibracji, chroniąca zamrożony hold-out M3."""

import argparse
import sys
from pathlib import Path

import yaml

from krakbus.calib import fit
from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.config import DEFAULT_CONFIG, ROOT


def main(argv=None):
    """Uruchamia interfejs CLI: Publiczna bramka pojedynczej kalibracji, chroniąca zamrożony hold-out M3.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.

    Raises:
        ValueError: Najpierw zamroź leave-line-out przed kalibracją linii walidacyjnej.
    """
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--registry", type=Path, default=ROOT / "configs/calib")
    parser.add_argument("--route")
    options, remaining = parser.parse_known_args(sys.argv[1:] if argv is None else argv)
    protected = set(
        yaml.safe_load(DEFAULT_CONFIG.read_text())["calibration"]["validation_routes"]
    )
    if options.route in protected:
        if not (options.registry / "global.yaml").exists():
            raise ValueError(
                "najpierw zamroź leave-line-out przed kalibracją linii walidacyjnej"
            )
        require_loo_freeze(ModelRegistry.load(options.registry), [options.route])
    if options.route is not None:
        remaining += ["--route", options.route]
    fit.main(remaining)


if __name__ == "__main__":
    main()
