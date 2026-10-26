"""Wspolny format logowania dla komend projektu."""

import logging

FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"


def setup_logging(level: int = logging.INFO) -> None:
    """Ustawia wspólny format i próg logowania komend.

    Args:
        level: Próg biblioteki logging, np. logging.INFO.
    """
    logging.basicConfig(level=level, format=FORMAT, datefmt="%H:%M:%S")
