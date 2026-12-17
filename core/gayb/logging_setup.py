"""Journalisation centralisée (exigence Phase 1 : système de journalisation)."""

from __future__ import annotations

import logging
import logging.handlers
from datetime import datetime, timezone

from gayb.config import LOGS_DIR

_FORMAT = "%(asctime)s %(levelname)s %(name)s :: %(message)s"


def setup_logging(level: int = logging.INFO) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logfile = LOGS_DIR / f"gayb-core-{datetime.now(timezone.utc):%Y%m%d}.log"
    handler = logging.handlers.RotatingFileHandler(
        logfile, maxBytes=2_000_000, backupCount=7, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter(_FORMAT))
    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter(_FORMAT))

    root = logging.getLogger()
    root.setLevel(level)
    for existing in list(root.handlers):
        root.removeHandler(existing)
    root.addHandler(handler)
    root.addHandler(console)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
