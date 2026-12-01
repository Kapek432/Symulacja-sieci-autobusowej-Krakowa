"""Buduje zdarzenia i rejestr dni w oddzielnym katalogu eksperymentu M6."""

import sys
from dataclasses import replace
from pathlib import Path

from krakbus.config import load_config
from krakbus.logger import setup_logging
from krakbus.observed.pipeline import run

output = Path(sys.argv[1]).resolve()
config = load_config()
if output == config.data.processed_dir.resolve():
    raise ValueError("Podaj osobny katalog wyników M6.")
setup_logging()
run(replace(config, data=replace(config.data, processed_dir=output)))
