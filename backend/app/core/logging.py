"""Configuration de la journalisation de l'application (niveau lu dans LOG_LEVEL).

Uvicorn configure ses propres loggers mais pas ceux de l'application : sans ceci,
les `logger.info` des nœuds du graphe n'apparaîtraient pas dans `docker compose logs`.
"""

import logging

from app.core.config import get_settings

FORMAT = "%(asctime)s %(levelname)-7s %(name)s : %(message)s"


def configure_logging() -> None:
    level = getattr(logging, get_settings().log_level.upper(), logging.INFO)
    logging.basicConfig(level=level, format=FORMAT, datefmt="%H:%M:%S")
    # Bibliothèques bavardes en DEBUG/INFO
    for name in ("httpx", "httpcore", "pymongo", "chess.engine"):
        logging.getLogger(name).setLevel(logging.WARNING)
